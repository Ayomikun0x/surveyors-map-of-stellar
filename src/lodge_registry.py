import json, os, sys, tomllib
from stellar_sdk import Address, Keypair, Network, SorobanServer, TransactionBuilder, scval
from stellar_sdk.soroban_rpc import GetTransactionStatus
CONTRACT="CCD2YYLJ6OBRHPHABCDD23MRVNXGMBAQFEA4CYKMFVTTFZRB4WZL5WPF"
SNAP="01f7bf98f771a14b189a334cf0448e3ab9bd47270fbe50388f2698695f44a477"
with open(os.path.expanduser("~/.config/stellar/identity/surveyor.toml"),"rb") as f: ident=tomllib.load(f)
kp=None
for v in ident.values():
    if isinstance(v,str):
        for fn in (Keypair.from_secret, Keypair.from_mnemonic_phrase):
            try: kp=fn(v); break
            except Exception: pass
    if kp: break
server=SorobanServer("https://soroban-testnet.stellar.org")
args=[scval.to_address(kp.public_key),scval.to_string("2026-12-18"),scval.to_bytes(bytes.fromhex(SNAP)),scval.to_uint32(65),scval.to_uint64(8961672606)]
acct=server.load_account(kp.public_key)
tx=TransactionBuilder(acct,Network.TESTNET_NETWORK_PASSPHRASE,base_fee=1000000).append_invoke_contract_function_op(CONTRACT,"lodge",args).set_timeout(120).build()
tx=server.prepare_transaction(tx); tx.sign(kp)
resp=server.send_transaction(tx); print("lodge sent",resp.hash,resp.status,flush=True)
got=server.poll_transaction(resp.hash,max_attempts=30); print("lodge final",got.status,"ledger",got.ledger)
assert got.status==GetTransactionStatus.SUCCESS
for fn,a in [("get",[scval.to_string("2026-12-18")]),("dates",[])]:
    acct=server.load_account(kp.public_key)
    tx=TransactionBuilder(acct,Network.TESTNET_NETWORK_PASSPHRASE,base_fee=100000).append_invoke_contract_function_op(CONTRACT,fn,a).set_timeout(60).build()
    sim=server.simulate_transaction(tx)
    print("verify",fn,scval.to_native(sim.results[0].xdr) if sim.results else sim.error)
out={"network":"testnet","surveyor":kp.public_key,"contract_id":CONTRACT,"wasm_hash":"48d0669744315b44876ebf754e930fcecf52763ea36e0d352142c327e558723c","upload_tx":"035d754a373a2b83e425b815db860bd21f7e57546900b5b3d425d9fefbdcbe3d","create_tx":"de95684971825081c8d9a9a2ebad385bbeef53a623bc112126ecef01dc19f0e9","lodge_tx":resp.hash,"lodge_ledger":got.ledger,"date":"2026-12-18","snapshot_hash":SNAP,"parcels":65,"total_value_usd":8961672606,"explorer_contract":f"https://stellar.expert/explorer/testnet/contract/{CONTRACT}","explorer_lodge_tx":f"https://stellar.expert/explorer/testnet/tx/{resp.hash}"}
p=os.path.expanduser("~/workspace/surveyors-map-stellar/output/registry-testnet.json")
json.dump(out,open(p,"w"),indent=2); print(json.dumps(out,indent=2))
