# Changes — BLITE CHAT

All notable changes to this prototype. Dates are when the work landed.
*(Journal des versions, en anglais ; tenu à jour à partir d'ici — chaque changement de BLITE passe ici d'abord.)*

> **Prototype, never audited.** Versions are milestones, not releases. Nothing here is final or certified.

[README](README.md) · [Commands](COMMANDS.md) · [Security](SECURITY.md)

## 0.4-prototype — 2026-12-27

- 2026-12-27 — Roadmap : minage collectif vers un portefeuille public transparent (opt-in explicite, éteint par défaut ; sacrifice CPU, RAM et/ou VRAM au choix, limites réglables, arrêt d'urgence, seuils de chaleur ; jamais les portefeuilles personnels). Plan seulement, aucun code de minage ; bloqué légal/fiscal comme `/sacrifice` étape 7. Preuve : section `#roadmap-collective-mining` publiée FR/EN sur les 4 pages du site (nksys.org + nksec.lol), HTTP 200 vérifié.
- 2026-12-27 — README FR/EN : sections Windows et Linux/Kali séparées, commandes séparées. Windows : `py -3.12 blite.py` ; Linux/Kali : `python3 blite.py`, jamais `py` (sur Kali, `py` est un autre outil). Preuve : erreur Kali `NameError: name 'blite' is not defined` rapportée par Niko.
- 2026-12-27 — Roadmap : invitation valide pour x entrées (quota configurable par root, expiration, révocation signée, compteur non public). Plan seulement, rien de codé ; limite honnête notée (quota réel seulement avec changement de clé). Preuve : section `#roadmap-invitation-quota` publiée FR/EN sur les 4 pages du site (nksys.org + nksec.lol), HTTP 200 vérifié.

Rooms with roles: a room creator (**root**) and up to ten **quantops**.

### Added
- **Root identity and signed order registry.** Root's identity in a role room derives from the account key plus the
  room's root key, so it survives key changes and re-entry. Orders — quantops, mutes, sanctions, epoch, key envelopes —
  are signed and numbered on the Veilid DHT.
- **Room key rotation.** `/kick`, `/ban` and `/terminate` change the room key, so the removed person cannot read what
  comes next, even with a modified BLITE.
- **Operator commands:** `/kick`, `/ban NAME [seconds]`, `/terminate`, `/summon` (call an operator — once a day, both
  sides must accept), `/beacon` (open the room for five minutes), `/coup` and `/postuler` (vote to replace a quantop /
  apply to become one).
- **Root recovery on another computer.** With any invitation to the room plus your account or your 30 words, you become
  root again. A returning root re-reads its signed orders from the network *before* writing, so nothing is erased; if it
  cannot find them, it writes nothing and retries.
- **Game-mode roadmap** (design only, nothing coded): opt-in room invasion, defence keys vs invasion keys, a capped game
  pot funded only by root. See [roadmap-migration-vers-v2.md](roadmap-migration-vers-v2.md).

### Security
- **Memory-exhaustion countermeasure.** A member who floods one seat by constantly changing identity used to grow the
  per-identity tables (`lus`, `affiches`, names) without bound, with a quadratic name lookup. They are now capped at
  `max(512, 8 × places)` with least-recently-active eviction; an actively-speaking member is never evicted before stale
  ones.
- **Crypto confirmed sound** under adversarial review: 224-bit recovery-word seed → 128-bit account key; the account key
  is random, not derived from the password, so the root key cannot be brute-forced from the public salt; the room-key
  fingerprint is one-way; giant or deeply nested records are rejected cleanly.

### Tests
- 152 tests. Green with no network, in bytecode, and on a real Veilid node (all three room kinds, key change, root
  return, `/summon`, `/beacon`). New `Exploits` and `Cracking` classes cover the attacks above.

## 0.3-prototype — 2026-12-25

### Added
- One-file Veilid chat (`blite.py`), IRC-style: one room at a time, no member lists, no user accounts visible to others.
- Three room kinds — one-on-one (2), friends (32), large (1000) — each with its own size limit.
- Accounts with a Blake key and 30-word recovery; the key is encrypted by your password and sealed by a TPM chip
  (Windows/Linux) or the Keychain (Mac). Without a chip, BLITE says so and continues on the password alone.
- Email-code verification (local, optional SMTP — one-time, nothing kept).
- **Quantops** and `/silence` (mute), with signed operator orders.
- Bilingual French / English (`lang=en`), remembered between launches.
- `SECURITY.md`, `COMMANDS.md`, and installation guides (Windows via WSL, Linux, Mac), plus the optional **WIN2VEILID**
  SSH tunnel (server side tested 2026-12-25).
- GNU General Public License v2.

---
*Kept up to date from now on.*
