#![no_std]
// Survey Registry: lodge a dated survey snapshot hash on Stellar.
// Like lodging a survey plan at the land registry: anyone can verify
// a sheet existed on that date and was not quietly edited afterwards.
use soroban_sdk::{contract, contractimpl, contracttype, Address, BytesN, Env, String, Symbol, Vec};

#[contracttype]
#[derive(Clone)]
pub struct Lodgement {
    pub surveyor: Address,
    pub date: String,          // e.g. "2026-12-18"
    pub snapshot_hash: BytesN<32>,
    pub parcels: u32,
    pub total_value_usd: u64,
    pub ledger: u32,
}

#[contracttype]
pub enum DataKey { Lodgement(String), Dates }

#[contract]
pub struct SurveyRegistry;

#[contractimpl]
impl SurveyRegistry {
    /// Lodge one survey. One lodgement per date; cannot be overwritten.
    pub fn lodge(env: Env, surveyor: Address, date: String,
                 snapshot_hash: BytesN<32>, parcels: u32, total_value_usd: u64) {
        surveyor.require_auth();
        let key = DataKey::Lodgement(date.clone());
        assert!(!env.storage().persistent().has(&key), "date already lodged");
        let entry = Lodgement { surveyor, date: date.clone(), snapshot_hash,
            parcels, total_value_usd, ledger: env.ledger().sequence() };
        env.storage().persistent().set(&key, &entry);
        let mut dates: Vec<String> = env.storage().persistent()
            .get(&DataKey::Dates).unwrap_or(Vec::new(&env));
        dates.push_back(date);
        env.storage().persistent().set(&DataKey::Dates, &dates);
        env.events().publish((Symbol::new(&env, "lodged"),), entry.snapshot_hash);
    }
    pub fn get(env: Env, date: String) -> Option<Lodgement> {
        env.storage().persistent().get(&DataKey::Lodgement(date))
    }
    pub fn dates(env: Env) -> Vec<String> {
        env.storage().persistent().get(&DataKey::Dates).unwrap_or(Vec::new(&env))
    }
}
