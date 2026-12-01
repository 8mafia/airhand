//! Administrator-controlled device identity and policy. This database is separate
//! from the original relay binding database; the administrator never receives
//! the device's enrollment credential or end-to-end identity private key.
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use airhand_proto::signal::DeviceCredential;
use anyhow::{Context, Result};
use rusqlite::{Connection, OptionalExtension, TransactionBehavior, params};
use sha2::{Digest, Sha256};

const SCHEMA: &str = include_str!("managed_schema.sql");
const MAX_DEVICES: i64 = 1000;

#[derive(Clone)]
pub struct Managed {
    path: PathBuf,
}

#[derive(Clone)]
pub struct Policy {
    pub code: u32,
    pub pairing: String,
    pub revision: u64,
}

pub struct Observation {
    pub device_id: String,
    pub policy: Option<Policy>,
    pub created: bool,
}

fn now() -> i64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs() as i64
}

pub fn device_id(credential: &DeviceCredential) -> String {
    Sha256::digest(credential.bytes).iter().map(|b| format!("{b:02x}")).collect()
}

fn database(path: &Path) -> Result<Connection> {
    let db = Connection::open(path)?;
    db.busy_timeout(Duration::from_secs(5))?;
    db.execute_batch("PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL;")?;
    Ok(db)
}

fn policy(db: &Connection, id: &str) -> Result<Option<Policy>> {
    let stored: Option<(u32, String, i64)> = db.query_row(
        "SELECT control_code,pairing_code,revision FROM devices WHERE id=?1 AND enabled=1",
        [id],
        |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
    ).optional()?;
    let row = match stored {
        Some((code, pairing, revision)) => Some(Policy {
            code, pairing, revision: u64::try_from(revision).context("invalid policy revision")?,
        }),
        None => None,
    };
    if let Some(p) = &row {
        anyhow::ensure!((airhand_proto::CODE_MIN..=airhand_proto::CODE_MAX).contains(&p.code)
            && p.pairing.len() == 6 && p.pairing.bytes().all(|b| b.is_ascii_digit()),
            "invalid administrator policy");
    }
    Ok(row)
}

impl Managed {
    pub fn open(path: PathBuf) -> Result<Self> {
        if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
            std::fs::create_dir_all(dir)?;
        }
        let mut options = std::fs::OpenOptions::new();
        options.create(true).write(true).truncate(false);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        let file = options.open(&path)?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            file.set_permissions(std::fs::Permissions::from_mode(0o600))?;
        }
        drop(file);
        let db = database(&path)?;
        db.execute_batch("PRAGMA journal_mode=WAL;")?;
        db.execute_batch(SCHEMA)?;
        Ok(Self { path })
    }

    /// Enroll only as pending. The server never trusts a hostname or a
    /// control-code request as the identity of a device.
    pub async fn observe(&self, credential: DeviceCredential, name: String, os: String,
                         ip: String, allow_new: bool) -> Result<Observation> {
        let path = self.path.clone();
        let id = device_id(&credential);
        tokio::task::spawn_blocking(move || {
            let mut db = database(&path)?;
            let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
            let exists: bool = tx.query_row("SELECT EXISTS(SELECT 1 FROM devices WHERE id=?1)", [&id], |r| r.get(0))?;
            if !exists {
                anyhow::ensure!(allow_new, "new device registration is rate limited");
                let count: i64 = tx.query_row("SELECT COUNT(*) FROM devices", [], |r| r.get(0))?;
                anyhow::ensure!(count < MAX_DEVICES, "management device limit reached");
            }
            let name: String = name.chars().take(128).collect();
            let os: String = os.chars().take(128).collect();
            let ts = now();
            tx.execute(
                "INSERT INTO devices(id,reported_name,os,ip,first_seen,last_seen) VALUES(?1,?2,?3,?4,?5,?5)
                ON CONFLICT(id) DO UPDATE SET reported_name=excluded.reported_name, os=excluded.os, ip=excluded.ip, last_seen=excluded.last_seen",
                params![id, name, os, ip, ts],
            )?;
            let current = policy(&tx, &id)?;
            tx.commit()?;
            Ok(Observation { device_id: id, policy: current, created: !exists })
        }).await.context("management database task failed")?
    }

    /// An applied revision is a short lease. A stale/disabled policy or
    /// unavailable database closes the connection; an offline host receives
    /// the latest policy upon reconnection.
    pub async fn heartbeat(&self, id: String, revision: u64) -> Result<bool> {
        let revision = i64::try_from(revision).context("policy revision exceeds SQLite range")?;
        let path = self.path.clone();
        tokio::task::spawn_blocking(move || {
            let db = database(&path)?;
            let ts = now();
            let count = db.execute(
                "UPDATE devices SET last_seen=?1,last_online=?1,applied_revision=?2 WHERE id=?3 AND enabled=1 AND revision=?2",
                params![ts, revision, id],
            )?;
            Ok(count == 1)
        }).await.context("management heartbeat task failed")?
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[tokio::test]
    async fn pending_identity_policy_and_revocation() {
        let dir = std::env::temp_dir().join(format!("airhand-managed-{:016x}", rand::random::<u64>()));
        let path = dir.join("devices.db");
        let manager = Managed::open(path.clone()).unwrap();
        let credential = DeviceCredential { bytes: [7;32] };
        let other = DeviceCredential { bytes: [8;32] };
        assert!(manager.observe(other.clone(), "PC".into(), "Linux".into(), "127.0.0.1".into(), false).await.is_err());
        let first = manager.observe(credential.clone(), "PC".into(), "Linux".into(), "127.0.0.1".into(), true).await.unwrap();
        assert!(first.created && first.policy.is_none());
        let db = database(&path).unwrap();
        db.execute("UPDATE devices SET control_code=100001,pairing_code='834205',enabled=1,revision=1 WHERE id=?1", [&first.device_id]).unwrap();
        let next = manager.observe(credential, "PC-renamed".into(), "Linux".into(), "192.0.2.1".into(), false).await.unwrap();
        assert_eq!(next.device_id, first.device_id);
        assert!(!next.created);
        let p = next.policy.unwrap();
        assert_eq!((p.code, p.revision), (100001, 1));
        assert!(manager.heartbeat(first.device_id.clone(), 1).await.unwrap());
        assert!(manager.observe(other, "PC-renamed".into(), "Linux".into(), "192.0.2.1".into(), true).await.unwrap().policy.is_none());
        db.execute("UPDATE devices SET enabled=0,revision=2 WHERE id=?1", [&first.device_id]).unwrap();
        assert!(!manager.heartbeat(first.device_id, 1).await.unwrap());
        drop(db);
        let _ = std::fs::remove_dir_all(dir);
    }
}
