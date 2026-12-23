# 📚 Cardano CLI MCP — Tools Reference

Auto-generated từ `server.py` — **55 tools**.

Tất cả tools chạy **offline** (không cần node) trừ khi ghi chú khác.
File output được ghi vào thư mục workspace.

## address (4)

| Tool | Mô tả |
|---|---|
| `address_build` | Build a Shelley payment address, optionally with stake delegation. |
| `address_info` | Print information about a Cardano address. |
| `address_key_gen` | Generate a payment address key pair (verification + signing key). |
| `address_key_hash` | Print the hash of a payment verification key. |

## cli (1)

| Tool | Mô tả |
|---|---|
| `cli_version` | Get the cardano-cli version. |

## create (2)

| Tool | Mô tả |
|---|---|
| `create_multisig_script` | Create a multi-sig native script (JSON) from a list of key hashes. |
| `create_time_locked_multisig_script` | Create a time-locked multi-sig native script. |

## drep (6)

| Tool | Mô tả |
|---|---|
| `drep_id` | Generate a DRep ID from a verification key. |
| `drep_key_gen` | Generate DRep (Delegate Representative) verification and signing keys. |
| `drep_metadata_hash` | Calculate the hash of a DRep metadata file. |
| `drep_registration_cert` | Create a DRep registration certificate. |
| `drep_retirement_cert` | Create a DRep retirement certificate. |
| `drep_update_cert` | Create a DRep update certificate (update DRep metadata). |

## get (1)

| Tool | Mô tả |
|---|---|
| `get_key_hashes` | Get payment key hashes for multiple verification key files at once. |

## governance (4)

| Tool | Mô tả |
|---|---|
| `governance_action_create_info` | Create an info governance action. |
| `governance_action_view` | View a governance action file. |
| `governance_vote_create` | Create a governance vote. |
| `governance_vote_view` | View a governance vote file. |

## hash (3)

| Tool | Mô tả |
|---|---|
| `hash_anchor_data` | Compute the hash of anchor data (for governance anchors). |
| `hash_genesis_file` | Compute the hash of a genesis file. |
| `hash_script` | Compute the hash of a script file. |

## key (4)

| Tool | Mô tả |
|---|---|
| `key_derive_from_mnemonic` | Derive a signing key from a mnemonic sentence. |
| `key_generate_mnemonic` | Generate a mnemonic sentence for key derivation. |
| `key_non_extended_key` | Get a non-extended verification key from an extended verification key. |
| `key_verification_key` | Extract verification key from a signing key. |

## list (1)

| Tool | Mô tả |
|---|---|
| `list_workspace_files` | List all files in the workspace directory. |

## multisig (3)

| Tool | Mô tả |
|---|---|
| `multisig_address_build` | Build a multi-sig payment address from a native script. |
| `multisig_transaction_build` | Build a transaction spending from a multi-sig (script) address. |
| `multisig_transaction_build_raw` | Build a raw multi-sig transaction (offline, manual fee). |

## node (4)

| Tool | Mô tả |
|---|---|
| `node_issue_op_cert` | Issue a node operational certificate. |
| `node_key_gen` | Generate node operator cold key pair and certificate counter. |
| `node_key_gen_kes` | Generate KES (Key Evolving Signature) operational key pair. |
| `node_key_gen_vrf` | Generate VRF (Verifiable Random Function) key pair. |

## read (1)

| Tool | Mô tả |
|---|---|
| `read_workspace_file` | Read the contents of a file in the workspace directory. |

## script (1)

| Tool | Mô tả |
|---|---|
| `script_hash` | Compute the hash of a native script file. |

## stake (9)

| Tool | Mô tả |
|---|---|
| `stake_address_build` | Build a stake address. |
| `stake_address_deregistration_cert` | Create a stake address deregistration certificate. |
| `stake_address_key_gen` | Generate a stake address key pair. |
| `stake_address_registration_cert` | Create a stake address registration certificate. |
| `stake_delegation_cert` | Create a stake delegation certificate (delegate to a stake pool). |
| `stake_pool_deregistration_cert` | Create a stake pool deregistration certificate. |
| `stake_pool_id` | Build a stake pool ID from the offline cold key. |
| `stake_pool_metadata_hash` | Calculate the hash of a stake pool metadata file. |
| `stake_pool_registration_cert` | Create a stake pool registration certificate. |

## transaction (10)

| Tool | Mô tả |
|---|---|
| `transaction_assemble` | Assemble a transaction body and witnesses into a signed transaction. |
| `transaction_build` | Build a balanced transaction (auto-calculates fees). |
| `transaction_build_raw` | Build a raw transaction (manual fee, no node required). |
| `transaction_calculate_min_fee` | Calculate the minimum fee for a transaction. |
| `transaction_calculate_min_required_utxo` | Calculate the minimum required UTxO for a transaction output. |
| `transaction_hash_script_data` | Calculate the hash of script data (for Plutus script transactions). |
| `transaction_policyid` | Calculate the Policy ID from a monetary policy script. |
| `transaction_sign` | Sign a transaction with one or more signing keys. |
| `transaction_txid` | Print the transaction ID of a signed transaction. |
| `transaction_witness` | Create a transaction witness for a specific signing key (partial signing). |

## vote (1)

| Tool | Mô tả |
|---|---|
| `vote_delegation_cert` | Create a vote delegation certificate (delegate voting power to a DRep). |
