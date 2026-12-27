# BLITE CHAT: security

*[Version française plus bas](#sécurité)*

[README](FUCKING-READ-ME-YOU-JERK.md) · [Commands](COMMANDS.md) · [Changes](CHANGES.md)

> **Prototype, never audited. Do not use it for anything where your security is at stake.**

## Found a problem?

Tell the person who gave you BLITE, in private, before telling anyone else, or write to **blite@nksys.org**. Say what you did, what
happened, and which version you have. Never send your Blake key, your 30 words, your password or an invitation. Only the latest version gets fixes.

## What it does

- Messages are encrypted and signed on your computer before they leave it.
- Your key is locked by your password, and by the security chip when there is one.
- Hidden characters are removed from what others send you.
- Libraries have fixed versions and fingerprints: any other file is refused.
- The tables that track who has written are capped. A member who floods them by constantly changing identity cannot exhaust your memory.
- In a room with a root, a kick, ban or terminate changes the room key. The person cannot read what comes next, even with a modified BLITE.

## What it does not do

- **An invitation is a key.** Whoever has it can read the room and erase messages from it. BLITE puts yours back while it is open.
- No forward secrecy: with your Blake key and the invitation, someone can read what is still in the room.
- It does not hide that you use Veilid, or when.
- It cannot protect you from malicious software already on your computer.
- Someone can run a modified BLITE that ignores the rules of the screen. `/silence` is only a rule of the screen.
- **The key changes only when root's program is running.** Until then, someone kicked by a quantop can still read with a modified BLITE.
- A kick or ban targets a key, not a person. Whoever wrote under several names keeps access through the others.
- **Whoever has root's 30 words, or account, and any invitation to the room is root.** Root's program remembers the keys of those who wrote, to send them the next room key.
- When root comes back on another computer, BLITE trusts the orders it finds on the Veilid network, and writes nothing until it finds them.
- `/beacon` is public: anyone can see it, copy it, erase it or flood it. A slow calculation makes that costly, not impossible.

## Protect yourself

- Keep your key and your 30 words on paper, offline. Nobody should ever ask you for them.
- In a one-on-one room, compare the 8 words of `/controle` out loud.
- Never open port 5959 to the Internet: it gives control of your node.

---

## Sécurité

> **Prototype, jamais audité. N'y mets rien dont ta sécurité dépend.**

### Tu as trouvé un problème ?

Dis-le en privé à la personne qui t'a donné BLITE, avant d'en parler ailleurs, ou écris à **blite@nksys.org**. Dis ce que tu as fait,
ce qui est arrivé, et ta version. N'envoie jamais ta clé Blake, tes 30 mots, ton mot de passe ni une invitation. Seule la dernière version est corrigée.

### Ce qu'il fait

- Les messages sont chiffrés et signés sur ton ordinateur avant de partir.
- Ta clé est verrouillée par ton mot de passe, et par la puce de sécurité quand il y en a une.
- Les caractères cachés sont retirés de ce que les autres t'envoient.
- Les bibliothèques ont une version et une empreinte fixes : tout autre fichier est refusé.
- Les tables qui suivent qui a écrit sont bornées. Un membre qui les inonde en changeant d'identité sans cesse ne peut pas épuiser ta mémoire.
- Dans un salon avec root, un kick, un ban ou un terminate change la clé du salon. La personne ne peut pas lire la suite, même avec un BLITE modifié.

### Ce qu'il ne fait pas

- **Une invitation est une clé.** Qui l'a peut lire le salon et y effacer des messages. BLITE remet les tiens tant qu'il est ouvert.
- Pas de confidentialité persistante : avec ta clé Blake et l'invitation, on peut lire ce qui reste dans le salon.
- Il ne cache pas que tu utilises Veilid, ni quand.
- Il ne te protège pas d'un logiciel malveillant déjà sur ton ordinateur.
- Quelqu'un peut utiliser un BLITE modifié qui ignore les règles de l'écran. `/silence` est seulement une règle de l'écran.
- **La clé change seulement quand le programme de root est ouvert.** D'ici là, une personne expulsée par un quantop peut encore lire avec un BLITE modifié.
- Un kick ou un ban vise une clé, pas une personne. Qui a écrit sous plusieurs noms garde l'accès par les autres.
- **Qui a les 30 mots de root, ou son compte, et n'importe quelle invitation du salon est root.** Son programme retient les clés de ceux qui ont écrit, pour leur envoyer la prochaine clé du salon.
- Quand root revient sur un autre ordinateur, BLITE se fie aux ordres qu'il trouve sur le réseau Veilid, et n'écrit rien avant de les avoir trouvés.
- `/beacon` est public : n'importe qui peut le voir, le copier, l'effacer ou l'inonder. Un calcul lent rend ça coûteux, pas impossible.

### Protège-toi

- Garde ta clé et tes 30 mots sur papier, hors ligne. Personne n'a à te les demander.
- Dans un salon à deux, compare de vive voix les 8 mots de `/controle`.
- N'ouvre jamais le port 5959 sur Internet : il donne le contrôle de ton nœud.
