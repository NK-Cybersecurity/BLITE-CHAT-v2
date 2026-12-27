# BLITE CHAT: commands

*[Version française plus bas](#commandes)*. Commands are the same in every language.

[README](FUCKING-READ-ME-YOU-JERK.md) · [Security](SECURITY.md) · [Changes](CHANGES.md)

## Everyone

| Command | What it does |
|---|---|
| `/nom X` | Change your name to X |
| `/nom` | Pick a random name |
| `/controle` | One-on-one rooms: show 8 words to compare out loud with the other person |
| `/inviter` | Show the invitation. Whoever has it can enter. In a room with a root, only root can |
| `/quitter` | Leave the room and remove your messages from it |
| `/aide` | Help |

Enter sends, Shift+Enter starts a new line. Right-click a message to copy only its text.

## Rooms with a root

Whoever creates a "Friends" or "Large" room is its **root**. Root names up to ten **quantops**. One-on-one rooms have no roles.
`NAME` must have written at least once. If two people have the same name, the second is `NAME#2`.

| Command | Who | What it does |
|---|---|---|
| `/summon` | members | Call an operator, once a day. You both compare 8 words out loud, then you both accept |
| `/postuler TEXT` | members | Apply to become a quantop, once a day. Quantops vote, root decides |
| `/silence NAME SECONDS` | quantops, root | They see nothing for that time (7 days at most) |
| `/kick NAME` | quantops, root | They lose the room key. They come back only with a new invitation |
| `/ban NAME HOURS` | quantops, root | Blocked from 1 to 8760 hours, then back automatically |
| `/accepter N`, `/refuser N` | whoever got request N | Answer a call, a postcard or an application |
| `/vote N oui`, `/vote N non` | quantops | Vote yes or no. You can change it until the end |
| `/coup NAME` | quantops | 24-hour vote to remove another quantop. At least three quantops, one coup a week |
| `/annuler` | root | Cancel a coup, during the vote or in the 7 days after |
| `/terminate NAME` | root | Blocked forever |
| `/quantop NAME`, `/dequantop NAME` | root | Name or remove a quantop |
| `/beacon TEXT` | root | Anyone can see the room for 5 minutes and send a postcard. You accept or refuse each one |

To shorten a ban, root types `/ban NAME 1`. If a quantop gave that ban, remove them first with `/dequantop`.
It only works if root has seen that person write since opening BLITE.

**Leaving your own room, or losing your computer.** You become root again with any invitation to that room, and your account or your 30 words.
Keep a copy of the invitation with your 30 words. While you are away, nobody can invite people or change the key.
On a new computer, someone whose ban ends, or who was away for a long time, may need a new invitation.
To answer a beacon: "Rooms open right now" on the room screen.

## Not available yet

`/sacrifice` (ask for computing power for the cause) is only a plan. Nothing mines, nothing is paid.

---

## Commandes

Les commandes sont les mêmes dans toutes les langues.

### Tout le monde

| Commande | Ce qu'elle fait |
|---|---|
| `/nom X` | Change ton nom pour X |
| `/nom` | Prend un nom au hasard |
| `/controle` | Salon à deux : montre 8 mots à comparer de vive voix |
| `/inviter` | Montre l'invitation. Qui l'a peut entrer. Dans un salon avec root, root seulement |
| `/quitter` | Quitte le salon et en retire tes messages |
| `/aide` | Aide |

### Salons avec root

Qui crée un salon « Entre amis » ou « Grand » en est **root**. Root nomme jusqu'à dix **quantops**. Les salons à deux n'ont pas de rôles.
`NOM` doit avoir écrit au moins une fois. Si deux personnes ont le même nom, la deuxième est `NOM#2`.

| Commande | Qui | Ce qu'elle fait |
|---|---|---|
| `/summon` | membres | Appelle un opérateur, une fois par jour. Vous comparez 8 mots de vive voix, puis vous acceptez tous les deux |
| `/postuler TEXTE` | membres | Demande à devenir quantop, une fois par jour. Les quantops votent, root décide |
| `/silence NOM SECONDES` | quantops, root | La personne ne voit plus rien pendant ce temps (7 jours au plus) |
| `/kick NOM` | quantops, root | Perd la clé du salon. Revient seulement avec une nouvelle invitation |
| `/ban NOM HEURES` | quantops, root | Bloquée de 1 à 8760 heures, puis de retour toute seule |
| `/accepter N`, `/refuser N` | qui a reçu la demande N | Répond à un appel, une carte postale ou une candidature |
| `/vote N oui`, `/vote N non` | quantops | Vote. Tu peux changer d'avis jusqu'à la fin |
| `/coup NOM` | quantops | Vote de 24 heures pour renverser un autre quantop. Au moins trois quantops, un coup par semaine |
| `/annuler` | root | Annule un coup, pendant le vote ou dans les 7 jours après |
| `/terminate NOM` | root | Bloquée pour toujours |
| `/quantop NOM`, `/dequantop NOM` | root | Nomme ou retire un quantop |
| `/beacon TEXTE` | root | Tout le monde voit le salon 5 minutes et peut envoyer une carte postale. Tu acceptes ou refuses chacune |

Pour raccourcir un ban, root tape `/ban NOM 1`. Si c'est un quantop qui l'avait donné, retire-le d'abord avec `/dequantop`.
Ça marche seulement si root a vu cette personne écrire depuis qu'il a ouvert BLITE.

**Quitter ton propre salon, ou perdre ton ordinateur.** Tu redeviens root avec n'importe quelle invitation de ce salon, et ton compte ou tes 30 mots.
Garde une copie de l'invitation avec tes 30 mots. Pendant ton absence, personne ne peut inviter ni changer la clé.
Sur un nouvel ordinateur, une personne dont le ban finit, ou absente depuis longtemps, peut avoir besoin d'une nouvelle invitation.
Pour répondre à une balise : « Salons ouverts en ce moment », à l'écran du choix de salon.

### Pas encore disponible

`/sacrifice` (demander du calcul pour la cause) est seulement un plan. Rien ne mine, rien n'est payé.
