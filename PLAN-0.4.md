# BLITE CHAT 0.4 : plan

Demandes de l'opérateur du 25 décembre 2026. Prototype, jamais audité.

## État au 27 décembre 2026 (vérité disque, pas le plan)
- **Étapes 1 à 6 : codées et essayées.** 145 essais : 138 verts sans réseau, en source et en bytecode, et 7 sur le vrai nœud Veilid de cet ordinateur
  (les trois genres de salon, changement de clé, retour de root, `/summon`, `/beacon`).
- **Étape 7 (`/sacrifice`) : pas codée.** Bloquée tant que les 4 points (organisme, portefeuille, fiscalité, rentabilité) ne sont pas réglés.
- **Pas essayé :** deux ordinateurs différents, une vraie conversation de plus de trois personnes, un `/coup` de 24 h en temps réel (l'heure est simulée).
- **Trouvé en route :** l'étape 2 ne marchait pas sur un vrai nœud. `T.TypedKey` n'existe pas dans Veilid 0.6.0 : tout salon avec root plantait en boucle.
  Le réseau simulé ne pouvait pas le voir.

### Ce que j'ai décidé en codant
- **Qui n'a rien écrit ne prend aucune place**, donc root ne le connaît pas : si la clé change avant son premier message, il faut le réinviter. Le salon le dit.
- **Un coup demande au moins deux oui**, donc trois quantops en tout. À deux, l'un renverserait l'autre tout seul.
- Les 24 heures et la semaine partent du moment où chaque BLITE a vu le vote : antidater un coup ne presse personne.
- Commandes ajoutées pour répondre : `/accepter N`, `/refuser N`, `/vote N oui|non`, `/annuler`. Un numéro ne s'imite pas, un nom oui.
- Un ordre de quantop ne fait changer la clé qu'une fois par minute au plus. Root n'attend jamais.
- **Root peut revenir.** Sa clé se recalcule à partir de son compte et d'un nombre au hasard écrit dans l'invitation (`blite:genre:secret:root:sel`). Il reprend
  d'abord ses ordres signés sur le réseau : sinon, son premier ordre effacerait les bans et les quantops. Deux ordinateurs root en même temps, ça marche aussi.
- Pas fait : l'accord de l'organisme pour dépasser dix quantops. L'organisme n'a pas encore de clé.

### Terrain préparé pour la suite
Champs réservés dans le registre signé de root : `cause`, `sacrifice`, `jeu`. La version actuelle les ignore sans planter (essayé). `compte_a_rebours()` calcule
la semaine entre deux sacrifices. Rien ne mine, rien ne paie, rien ne se connecte à une blockchain.

## Ce qu'on veut

Deux niveaux dans un salon : **root**, la personne qui l'a créé, et les **quantops**, qu'elle nomme. Des sanctions, un appel à l'aide, et une
porte qu'on ouvre cinq minutes. Personne ne voit la liste des autres ni leur nombre, pas même les quantops.

| Commande | Tout le monde | Quantop | Root |
|---|:-:|:-:|:-:|
| `/nom` `/controle` `/quitter` `/aide` | oui | oui | oui |
| `/summon` : appeler un opérateur, une fois par jour | oui | | |
| `/silence NOM SECONDES` : la personne ne voit plus rien | | oui | oui |
| `/kick NOM` : perd la clé, revient seulement si on la réinvite | | oui | oui |
| `/ban NOM HEURES` : bloquée après la connexion | | oui | oui |
| `/terminate NOM` : bloquée pour toujours | | | oui |
| `/quantop NOM`, `/dequantop NOM` | | | oui |
| `/inviter` | | | oui |
| `/beacon` : salon visible de tous pendant 5 minutes | | | oui |
| `/sacrifice` : demander du calcul pour la cause, une fois par semaine | | oui | oui |
| Choisir le portefeuille de la cause | | | oui |
| `/coup NOM` : lancer un vote pour renverser un quantop | | oui | |
| `/postuler` : poser sa candidature comme quantop | oui | | |

`/inviter` passe à root seul : sinon une personne expulsée se fait réinviter par n'importe qui. Un quantop ne peut rien contre root ni contre un
autre quantop. Les salons « à deux » restent sans rôles.

Écrans, mot pour mot :
- ban : `you've been rekt (X hours:X Seconds remaining. stfu.)`
- terminate : `you've been rekt (FOREVER :D)`

## Comment ça tient

- **Nouvelle invitation.** Elle contient le secret du salon et la clé publique de root. Sans elle, n'importe qui pourrait se dire root. Les
  anciennes invitations continuent de marcher, sans rôles.
- **Registre d'ordres.** Un registre Veilid à part, que seule la clé de root peut écrire. Aujourd'hui, qui a l'invitation peut effacer n'importe
  quelle place : un ordre ne doit pas vivre là. Chaque quantop a le sien, nommé par root. Un ordre porte un numéro : en remettre un vieux ne fait rien.
- **Changement de clé.** Après un kick, un ban ou un terminate, root fabrique un nouveau secret et l'envoie chiffré à chaque personne admise,
  sans nom et avec du remplissage, pour que personne ne compte les destinataires.
- **Qui connaît les membres.** Seul le programme de root, pour envoyer les nouvelles clés. Il ne les affiche ni ne les compte à l'écran.
- **/summon.** Une demande scellée pour les opérateurs. Les deux côtés échangent des clés (X25519) ; BLAKE3 en tire la clé commune et les mêmes
  8 mots que `/controle`. Les deux acceptent, comme en Bluetooth, puis l'opérateur reçoit la clé du salon. La limite d'un par jour est vérifiée
  aussi chez l'opérateur.
- **/beacon.** Une annonce signée, avec son heure de fin, dans un registre public. Chaque visiteur y laisse une carte postale de 280 caractères,
  chiffrée pour root, de taille fixe. Root les lit une par une et accepte ou refuse. Le texte est nettoyé comme un message, sans lien cliquable.

## Quantops : dix au plus, et /coup

- **Dix quantops au maximum** sur tout le réseau d'un root. Chaque BLITE ignore le onzième, sauf avec un accord signé par la clé de l'organisme.
- **`/coup NOM`** : un quantop lance un vote contre un autre quantop, jamais contre root. Un seul coup à la fois, un par semaine sur tout le réseau.
- **Le vote dure 24 h.** Votent les autres quantops ; la personne visée est avertie, peut répondre, et ne vote pas. Il faut plus de la moitié de tous
  ceux qui ont le droit de voter, pas seulement de ceux qui ont répondu. Les votes sont signés et montrés à la fin seulement.
- **Le résultat s'applique sans attendre root** : chaque BLITE compte lui-même les signatures.
- **`/postuler`** : n'importe qui envoie une carte postale chiffrée aux admins. Ils votent pour un remplaçant, et root signe la nomination.
- **Contre une prise de contrôle** (six complices qui chassent les autres un par un) : un coup par semaine, root peut annuler pendant 7 jours, et aucun
  remplaçant n'entre sans la signature de root.

## /sacrifice : miner pour la cause

Une fois par semaine, un quantop ou root demande aux gens de prêter leur processeur ou leur carte graphique pour miner au profit de l'organisme.

- **Rien sans un oui.** Chaque demande montre : quoi (processeur ou carte graphique), combien (25 % par défaut), combien de temps (4 h au plus), pour
  qui, le portefeuille, et le fait que ça use de l'électricité à ses frais. Le bouton par défaut est « Non ». Pas de réponse veut dire non. Refuser
  n'a aucune conséquence, et les opérateurs ne savent pas qui a refusé.
- **Chacun choisit pour soi.** Pas besoin que tous disent oui : ça mine seulement chez ceux qui ont accepté.
- **Compte à rebours.** Après un sacrifice, le salon affiche toutes les heures :
  `X jours, X heures, X minutes et X secondes avant le prochain sacrifice.` Chaque BLITE le calcule seul à partir de la date signée du dernier
  sacrifice : rien ne passe sur le réseau, et un quantop ne peut pas raccourcir la semaine.
- **Toujours visible, toujours arrêtable.** Un bandeau tant que ça tourne, un bouton « Arrêter ». Fermer BLITE arrête tout. Rien ne redémarre seul.
  Arrêt sur batterie ou si la machine chauffe trop.
- **Un programme à part**, téléchargé seulement après le premier oui, avec son empreinte vérifiée. S'il était dans `blite.py`, les antivirus
  pourraient bloquer BLITE au complet, parce que beaucoup de virus minent en cachette.
- **Portefeuille fixé par root**, signé dans le registre d'ordres. Un quantop ne peut pas le changer. Tout changement s'affiche chez tout le monde.
- **Tout est public** : l'adresse, chaque entrée, chaque sortie et à quoi elle a servi. Monero, la monnaie habituelle du minage par processeur, cache
  ses comptes : il faudrait publier aussi la clé de lecture, et les sorties resteraient à déclarer à la main. Une monnaie à registre ouvert est plus simple.
- **Un seul total public.** Afficher le calcul par personne dirait combien de gens sont là.

À vérifier avant de coder : l'organisme existe et accepte ces dons ; qui tient les clés du portefeuille (deux personnes, idéalement) ; les règles
fiscales ; et combien ça rapporte vraiment, mesuré sur une machine. Ça pourrait donner moins que le coût de l'électricité.

## lang=en

- Le français reste la langue du code. Une table dans `blite.py` donne l'anglais de chaque phrase : BLITE reste un seul fichier.
- Choix par `blite.py lang=en`, puis gardé dans le profil. Sans choix : la langue de l'ordinateur, sinon le français.
- **Jamais traduits :** les mots de récupération et de contrôle (les deux côtés doivent voir les mêmes), les commandes, et le format des messages.
- Un essai compare la table au code : une phrase sans anglais, ou un `{nom}` oublié dans la traduction, le fait échouer.

## Limites, honnêtement

1. **Un BLITE modifié peut ignorer `/silence`.** Il a encore la clé. Seul un changement de clé l'arrête.
2. **Kick ou ban par un quantop quand l'ordinateur de root est éteint :** les BLITE normaux obéissent tout de suite, mais la clé change seulement
   quand root revient. D'ici là, un BLITE modifié peut encore lire.
3. **Un ban vise une clé, pas une personne.** Avec un nouveau compte, il faut quand même que root accepte.
4. **Le ban bloque les salons de ce root, pas tout BLITE.** Sinon, un inconnu qui t'invite pourrait tuer ton programme pour toujours. L'écran de ban
   garde un bouton « Quitter ce salon ».
5. **Le nombre de personnes se cache à l'écran, pas complètement sur le réseau.** Un BLITE modifié peut compter les places occupées, donc ceux qui ont
   écrit. Qui n'a jamais parlé n'occupe aucune place dans un salon avec root.
6. **Le registre des beacons est public : on peut l'inonder.** Un calcul lent (Argon2id) par annonce et par carte postale, et 50 cartes en attente
   au plus, le rendent coûteux, pas impossible.

## Ordre du travail

Chaque étape finit par des essais d'attaque verts et une vraie conversation Windows et Linux.

1. **Réparer d'abord** ce que la relecture du 25 décembre a trouvé : messages non lus perdus à la réouverture d'un salon « à deux », deux
   personnes qui se réécrivent sans fin à la même place, message retenu puis oublié après une inondation, vieux messages montrés en double,
   avis « envoie trop de messages » qui peut accuser la mauvaise personne.
2. Nouvelle invitation, registre d'ordres, root et quantops, `/silence`.
3. Changement de clé, `/kick`, `/ban`, `/terminate` et leurs écrans.
4. `/summon`.
5. `/beacon` et les cartes postales.
6. `/coup`, `/postuler` et la limite de dix.
7. `/sacrifice`, seulement une fois les quatre points à vérifier réglés.

## À décider

- Qui vote dans un coup ? Le plan dit : les quantops. Si tout le monde votait, une personne avec dix comptes voterait dix fois, et le total dirait
  combien de gens sont là.
- Limite 2 : accepter que la clé change au retour de root, ou donner la liste des membres aux quantops pour qu'ils la changent eux-mêmes ? Le plan
  prend le premier choix, parce que le second leur dirait combien de personnes sont là.
