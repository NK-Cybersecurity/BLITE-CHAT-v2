#) BLITE CHAT (Blake Light Chat)
#) // BLITE CHAT (Blake Light Chat) - prototype, for friends))
#) // here's what you need to get BLITE CHAT running on Windows 10 or 11 !!))
#) // en français : [LISEZ-MOI-TABARNAK.md](LISEZ-MOI-TABARNAK.md) ))

#) A private, IRC-style chat for friends, over the Veilid network. One room at a time, no member list and no accounts.



# **Prototype, never audited. Don't put anything on it that your safety depends on.**#

))## Install for WINDOWS 10, 11))

// WINDOWS ONLY in this section. On Linux/Kali, skip to the Linux/Kali section below.

// 1) THE DEPENDENCIES
// in a PowerShell window, elevated (administrator mode lulz), copy and paste the 2 lines below :


winget install -e --id Python.Python.3.12 --source winget --accept-package-agreements --accept-source-agreements; wsl --install -d Ubuntu

)/)/ the dependencies should start installing... wait a bit. there shouldn't be any red text !




)/)/) THEN YOU MUST RESTART THE COMPUTER!!!


// 2) THE VEILID NODE (Windows, through WSL Ubuntu)
// open « Ubuntu » from the Start menu, pick a Linux name and password, then copy this line
// (it's Veilid's official installer ; answer Enter to the questions)) :

curl -fsSL https://install.veilid.com/install.sh | sh

/)/)/) keep the Ubuntu window open while you chat : if you close it, Windows can stop the node.


// 3) BLITE on WINDOWS
// a normal PowerShell this time, NOT administrator, in the folder where you put blite.py :



py -3.12 blite.py lang=en




//)) on first launch, it asks permission to install its libraries. say yes, it takes a minute.
//)) WINDOWS command is `py -3.12 blite.py`. Do NOT use this command on Linux/Kali.


## Install for Linux / Kali

LINUX/KALI ONLY in this section. On Windows, use the Windows section above.

1. Python 3.12.5 or higher, with Tk and venv :

   sudo apt install python3 python3-tk python3-venv

2. A Veilid node on the same computer. Official guide : https://gitlab.com/veilid/veilid/-/blob/main/INSTALL.md
   Or Veilid's official installer :

   curl -fsSL https://install.veilid.com/install.sh | sh

3. BLITE on LINUX/KALI, in the folder where you put blite.py :

   python3 blite.py

   For English : `python3 blite.py lang=en`

**Never use `py` on Linux/Kali.** On Kali, `py` is a different tool, not Python — `py blite.py` fails with `NameError: name 'blite' is not defined`. The Linux/Kali command is always `python3 blite.py`. The `py -3.12` command is Windows only.

On first launch, it asks permission to install its libraries in its own folder (about 20 s).

To give it to a friend : send `blite.py`, that's all!!!!

BLITE only talks to `127.0.0.1:5959`. Never open this port on the Internet : it gives control of the node.


// $)      WIN2VEILID (optional, Windows) : without Ubuntu, through a tunnel
)//)         only if the person who invites you has a node on a server and gave you SSH access.
/)$)/              replace ACCOUNT and SERVER, then leave this window open while you chat :




ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5959:127.0.0.1:5959 ACCOUNT@SERVER




//) if it says port 5959 is already taken, you already have a node here : no need for the tunnel.
/)/ your messages are encrypted before they enter the tunnel, but the server sees when you connect and from where.
/)/ tried on 25 December 2026 against a node on a server : the Veilid 0.6.0 API answered through the tunnel. a real chat between two
/)/ computers through a tunnel : not tried yet. whoever holds the tunnel controls the node : the server owner gives each
/)/ friend a no-shell account with its own SSH key, never root.


//) TO REMEMBER
/)/ - never open port 5959 on the Internet, nor on your router : it gives control of the node.
// - your key and your 30 words : on paper, offline. nobody has to ask you for them.
// )- prototype, never audited. the limits are further down.
// )- a problem ? write to blite@nksys.org, or tell the person who gave you BLITE in private. see [SECURITY.md](SECURITY.md).




## In the room
Enter sends, Shift+Enter changes line. « Copy last message » and right-click copy the text alone, no name no time,
no trailing newline. Language, once is enough — Windows : `py -3.12 blite.py lang=en` ; Linux/Kali : `python3 blite.py lang=en` ; `lang=fr` to go back. The commands : [COMMANDS.md](COMMANDS.md). Security : [SECURITY.md](SECURITY.md). Changes : [CHANGES.md](CHANGES.md).


| Room | Seats | Per message |
|---|---|---|
| One-on-one | 2 | about 23,000 characters |
| Friends | 32 | about 31,000 characters |
| Large | 1000 | about 650 characters |

## Key and words
The Blake key and the 30 words come from the same secret. The key is encrypted by your password, then sealed : TPM chip on Windows and
Linux, Keychain on Mac. Without a chip, BLITE says so and carries on with the password alone. Broken computer or forgotten password :
« Recover with my 30 words ». Without the words or the computer, the account is lost.
If you created a room, keep its invitation too : with your 30 words, it makes you root again on another computer.


## Limits, honestly
- **The invitation is the key to the room.** Whoever has it can enter, read everything, and even erase other people's messages. One-on-one,
  it only works once ; check with `/controle` that it's the right person.
- **The room key changes after a kick or a ban only when root's program is open.** See [SECURITY.md](SECURITY.md).
- No forward secrecy : whoever gets your Blake key and the invitation can read what's left in the room.
- Messages stay a while on the Veilid network, encrypted. Each person keeps their own last 20. `/quitter` removes yours,
  not from other people's screens.
- BLAKE3 is for keys, codes and checks. It is not encryption : messages go through ChaCha20-Poly1305, signatures through Ed25519.
- The key is not « inside » the chip : the chip keeps the secret that opens it. Malicious software in your session sees everything.
- Email is verified only if you give a sending mailbox. That check is done by your computer : it proves nothing to others.
- 1000 people : that's the format's limit. Really tried with two only. A message takes 1 to 6 s, sometimes 20 s in a large room.


## Tried, not tried
- ✅ A real TPM chip on Windows 11 ; install on Windows and Linux ; Windows and Linux talking in all three kinds of room, through two
  Veilid nodes on the same computer.
- ✅ On one Veilid node : kick and key change, `/summon`, `/beacon`, three people at most. `/ban`, `/terminate`, `/coup` and `/postuler` : simulated network only.
- ✅ An SSH tunnel (WIN2VEILID) reaching a server node's local API, server side, on 25 December 2026.
- ❌ Two different computers ; Mac ; sending a real email ; a real chat through a tunnel.
- ❌ iPhone and Android : BLITE can't run there.


`test_blite.py` : the tests, with BLITE's own Python environment. `--reseau` adds the conversation over the real node.
`--bytecode` builds `dist/blite-312.pyc`, without source. It only works with the same Python version, and it decompiles :
it discourages curiosity, it protects no secret (there are none in it). For friends, `blite.py` is better : they can read it.


## Roadmap — invitation valid for x entries

*Plan only, still to be designed: none of this is coded.* Operator idea, 2026-12-27. Today, an invitation to a
friends or large room can be reused without limit by anyone who holds it. Planned: root sets a **configurable
quota** when creating an invitation (1, 5, 10 or x entries), an optional **expiration**, and can **revoke** it at
any time through a signed order. Every admitted entry is counted in the signed registry — root sees used and
remaining entries; the counter is never public and reveals neither the member list nor the member count.
Admissions would be numbered and replay-proof. Honest limit: as long as the invitation contains the room secret,
a modified BLITE holding it can ignore the quota; the bound becomes real only combined with key rotation when the
quota is exhausted, expired or revoked. Published on the site roadmap (FR/EN) the same day.


## Roadmap — collective mining into a public wallet

*Plan only, still to be designed: none of this is coded, and there is no mining code in BLITE.* Operator idea,
2026-12-27. Volunteers could pool part of their machine's capacity, with the result paid into a **transparent
public wallet** — a common pot for the cause, not personal income. **Explicit opt-in, off by default**, per
device; no hidden mining, ever (that would be cryptojacking). Each volunteer chooses what to **sacrifice —
CPU, RAM and/or VRAM** — with **adjustable limits** (percentage or core count, RAM cap, VRAM cap, allowed
hours, plugged-in only or battery too), an **always-visible emergency stop** (closing BLITE stops everything),
and **heat thresholds** with automatic throttling then shutdown, plus an honest electricity-cost and wear
warning before activation. Contributions add up into the public wallet, whose address and inflows/outflows
anyone can verify, with a signed ledger of contributions and spending. **Never personal wallets**: BLITE never
touches members' personal wallets, keys or funds; only the public pot receives, under governance rules shown
in advance. Blocked, honestly: like `/sacrifice` (step 7), this waits for legal and tax checks — organization
responsible for the public wallet, taxation, securities rules, electricity, terms of use — before any code.
Profitability not promised. Published on the site roadmap (FR/EN) the same day.


## License
GNU General Public License v2 — see [LICENSE](LICENSE).


)$)!) N I K 0 ! )N)K)S)E)C).)L)O)L)! :)
