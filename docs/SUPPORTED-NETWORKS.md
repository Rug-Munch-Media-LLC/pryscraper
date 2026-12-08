# Supported networks and assets

This is the truth for clients, agents and bots. `SUPPORTED_ASSETS` is a
**catalogue**; a 402 challenge advertises an entry only when a real verification
path exists (`has_verification_path`). For `eip155:*` that means an entry in
`EIP7702_RPC`; Solana has its own SPL verifier.

## Verifiable by default

| Network | CAIP-2 | Assets | Verifier |
|---|---|---|---|
| Base | `eip155:8453` | ETH, USDC, USDT, WETH | EIP-7702 receipt (`https://mainnet.base.org`) |
| Ethereum | `eip155:1` | ETH, USDC, USDT, WETH | EIP-7702 receipt (`https://eth.llamarpc.com`) |
| Polygon | `eip155:137` | POL, USDC, USDT, WETH | EIP-7702 receipt (`https://polygon.drpc.org`) |
| Arbitrum | `eip155:42161` | ARB, ETH, USDC, USDT, WETH | EIP-7702 receipt (`https://arb1.arbitrum.io/rpc`) |
| Optimism | `eip155:10` | ETH, USDC, USDT, WETH | EIP-7702 receipt (`https://mainnet.optimism.io`) |
| BNB Chain | `eip155:56` | ETH, USDC, USDT, WETH | EIP-7702 receipt |
| Avalanche | `eip155:43114` | ETH, USDC, USDT, WETH | EIP-7702 receipt |
| Base Sepolia | `eip155:84532` | USDC | EIP-7702 receipt (`https://sepolia.base.org`) |
| Solana | `solana:mainnet` | SOL, USDC, USDT | SPL `transferChecked` RPC verifier |

EVM RPC endpoints are env-overridable (`PRY_X402_<CHAIN>_RPC`). An empty RPC
entry removes that network from the advertised surface immediately — clients
can never select an option Pry cannot verify.

## Catalogued but NOT advertised

| Network | CAIP-2 | Why not offered |
|---|---|---|
| TRON | `tron:mainnet` | TRX/USDT entry is scaffolded — no TRC-20 settlement verifier is wired. `VERIFICATION_STATUS["tron"]["real"]` is `False`. |

TRON becomes payable only when a real verifier is implemented and the family
flag is set with evidence. Adding it to the table alone would recreate F5.

## Not supported

- **Bitcoin / BTC** — no verifier and no payTo address format. Enabling it needs
  a dedicated verifier, not just a catalogue row.
- Any network without an RPC/verifier or without a configured payTo wallet.

## Reporting credit

The F1/F4/F5 hardening in this release was prompted by a private, responsible
vulnerability report from **0xSCSamurai (dappconsulting)**. Thank you for the
pinned reproduction and the honest severity calibration.
