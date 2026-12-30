# Contributing to BLITE CHAT

*[Version française plus bas](#contribuer-à-blite-chat)*

[README](README.md) · [Commands](COMMANDS.md) · [Security](SECURITY.md) · [Changes](CHANGES.md)

> **Prototype, never audited.** Help is welcome, but nothing here is final or certified.

## Found a security problem?

Do **not** open a public issue or pull request for it. Follow [SECURITY.md](SECURITY.md): write to **blite@nksys.org**,
or see https://nksec.lol/.well-known/security.txt. Say what you did, what happened, and which version you have.

## Propose a change

1. Fork the repository and make a branch with a short name, for example `fix-paste-newline`.
2. Keep each pull request to one change. A small pull request gets read faster.
3. Say in the description what was wrong, what you changed, and how you tested it.
4. Write a line in [CHANGES.md](CHANGES.md) for anything people will notice.
5. The code, its names and its comments are in French. Keep the same style: short functions, a comment when the
   reason is not obvious, and no new library unless it is needed. A new library needs a fixed version and its
   SHA-256 fingerprints in `PAQUETS`, like the others.

## Test before you send

Run the tests with BLITE's own Python environment (created on first launch):

- Windows: `%LOCALAPPDATA%\BLITE\env-…\Scripts\python test_blite.py`
- Linux/Kali: `~/.local/share/blite/env-…/bin/python test_blite.py`
- Mac: `~/Library/Application Support/BLITE/env-…/bin/python test_blite.py`

The tests use a throwaway folder and a fake Veilid node in memory. `--reseau` adds a real conversation through
your local node. Every test must pass. A change without a test for it will be asked for one.

## Never put these in a pull request, an issue or a screenshot

Your Blake key, your 30 words, a password, an invitation (`blite:…`), SMTP logins, API keys, your IP address,
or paths from your computer. If you sent one by mistake, consider it lost: change it, then tell us.

## Be decent

Be kind and stay on the subject. No insults, harassment or threats against anyone. Criticize code, not people.
Pull requests or comments that break this are closed.

## License

BLITE CHAT is under the [GNU GPLv2](LICENSE). By sending a contribution, you agree that it is published under the
same license.

---

## Contribuer à BLITE CHAT

> **Prototype, jamais audité.** L'aide est bienvenue, mais rien ici n'est final ni certifié.

### Tu as trouvé un problème de sécurité ?

N'ouvre **pas** d'issue ni de demande de fusion publique pour ça. Suis [SECURITY.md](SECURITY.md) : écris à
**blite@nksys.org**, ou vois https://nksec.lol/.well-known/security.txt. Dis ce que tu as fait, ce qui est arrivé, et ta version.

### Proposer un changement

1. Fais une copie (fork) du dépôt et une branche au nom court, par exemple `corrige-collage`.
2. Une seule chose par demande de fusion. Une petite demande se lit plus vite.
3. Dis dans la description ce qui n'allait pas, ce que tu as changé et comment tu l'as essayé.
4. Écris une ligne dans [CHANGES.md](CHANGES.md) pour tout ce que les gens vont remarquer.
5. Le code, ses noms et ses commentaires sont en français. Garde le même style : fonctions courtes, un commentaire
   quand la raison n'est pas évidente, et aucune nouvelle bibliothèque sans besoin. Une nouvelle bibliothèque a une
   version fixe et ses empreintes SHA-256 dans `PAQUETS`, comme les autres.

### Essaie avant d'envoyer

Lance les essais avec le Python de l'environnement de BLITE (créé au premier lancement) :

- Windows : `%LOCALAPPDATA%\BLITE\env-…\Scripts\python test_blite.py`
- Linux/Kali : `~/.local/share/blite/env-…/bin/python test_blite.py`
- Mac : `~/Library/Application Support/BLITE/env-…/bin/python test_blite.py`

Les essais utilisent un dossier jetable et un faux nœud Veilid en mémoire. `--reseau` ajoute une vraie conversation
par ton nœud local. Tous les essais doivent passer. Un changement sans essai qui le couvre en recevra la demande.

### Ne mets jamais ça dans une demande de fusion, une issue ou une capture d'écran

Ta clé Blake, tes 30 mots, un mot de passe, une invitation (`blite:…`), des accès SMTP, des clés d'API, ton adresse IP
ou des chemins de ton ordinateur. Si tu en as envoyé un par erreur, considère-le perdu : change-le, puis dis-le-nous.

### Respect

Sois gentil et reste dans le sujet. Pas d'insultes, de harcèlement ni de menaces contre qui que ce soit. On critique
le code, pas les gens. Les demandes ou commentaires qui ne respectent pas ça sont fermés.

### Licence

BLITE CHAT est sous [GNU GPLv2](LICENSE). En envoyant une contribution, tu acceptes qu'elle soit publiée sous la même licence.
