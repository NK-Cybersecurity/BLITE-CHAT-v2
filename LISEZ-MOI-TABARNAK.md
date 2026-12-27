#) BLITE CHAT (Blake Light Chat)
#) // BLITE CHAT (Blake Light Chat) - prototype, entre amis))
#) // voici ce qu'il te faut pour faire marcher BLITE CHAT sous Windows 10 ou 11 !!))
#) // in English : [README.md](README.md) ))

#) Chat personnel entre amis, style IRC, par le réseau Veilid. Un seul salon à la fois, pas de liste ni de compte des membres.



# **Prototype, jamais audité. N'y mets rien dont ta sécurité dépend.**# 

))## Installer pour WINDOWS 10, 11))

// WINDOWS SEULEMENT dans cette section. Sous Linux/Kali, va à la section Linux/Kali plus bas.

// 1) LES DÉPENDANCES
// dans une fenêtre PowerShell, en élévation (mode administrateur lulz), copiez et collez les 2 lignes ci-dessous :


winget install -e --id Python.Python.3.12 --source winget --accept-package-agreements --accept-source-agreements; wsl --install -d Ubuntu

)/)/ les dépendances devraient s'installer... patiente un peu. il ne devrait pas y avoir de texte rouge !





)/)/) ENSUITE TU DOIS REDÉMARRER L'ORDINATEUR!!!


// 2) LE NOEUD VEILID (Windows, par WSL Ubuntu)
// ouvre « Ubuntu » dans le menu Démarrer, choisis un nom et un mot de passe Linux, puis copie cette ligne
// (c'est l'installateur officiel de Veilid ; réponds Entrée aux questions)) :

curl -fsSL https://install.veilid.com/install.sh | sh

/)/)/) garde la fenêtre Ubuntu ouverte pendant que tu chattes : si tu la fermes, Windows peut arrêter le noeud.


// 3) BLITE sous WINDOWS
// PowerShell normal cette fois, PAS administrateur, dans le dossier où tu as mis blite.py :



py -3.12 blite.py




//)) au premier lancement, il demande la permission d'installer ses bibliothèques. dis oui, ça prend une minute.
//)) La commande WINDOWS est `py -3.12 blite.py`. N'utilise PAS cette commande sous Linux/Kali.


## Installer pour Linux / Kali

LINUX/KALI SEULEMENT dans cette section. Sous Windows, utilise la section Windows ci-dessus.

1. Python 3.12.5 ou plus, avec Tk et venv :

   sudo apt install python3 python3-tk python3-venv

2. Un nœud Veilid sur le même ordinateur. Guide officiel : https://gitlab.com/veilid/veilid/-/blob/main/INSTALL.md
   Ou l'installateur officiel de Veilid :

   curl -fsSL https://install.veilid.com/install.sh | sh

3. BLITE sous LINUX/KALI, dans le dossier où tu as mis blite.py :

   python3 blite.py

   En anglais : `python3 blite.py lang=en`

**Jamais `py` sous Linux/Kali.** Sur Kali, `py` est un autre outil, pas Python — `py blite.py` plante avec `NameError: name 'blite' is not defined`. La commande Linux/Kali est toujours `python3 blite.py`. La commande `py -3.12` est Windows seulement.

Au premier lancement, il demande la permission d'installer ses bibliothèques dans son dossier à lui (environ 20 s).

Pour le donner à un ami : envoie `blite.py`, c'est tout!!!!

BLITE parle seulement à `127.0.0.1:5959`. N'ouvre jamais ce port sur Internet : il donne le contrôle du nœud.


// $)      WIN2VEILID (facultatif, Windows) : sans Ubuntu, par un tunnel
)//)         seulement si la personne qui t'invite a un noeud sur un serveur et t'a donné un accès SSH.
/)$)/              remplace COMPTE et SERVEUR, puis laisse cette fenêtre ouverte pendant que tu chattes :




ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5959:127.0.0.1:5959 COMPTE@SERVEUR




//) si ça dit que le port 5959 est déjà pris, tu as déjà un noeud ici : pas besoin du tunnel.
// tes messages sont chiffrés avant d'entrer dans le tunnel, mais le serveur voit quand tu te connectes et d'où.
// essayé le 25 décembre 2026 vers un noeud sur serveur : l'API Veilid 0.6.0 a répondu par le tunnel. un vrai chat entre deux
// ordinateurs par un tunnel : pas encore essayé. qui tient le tunnel contrôle le noeud : le propriétaire du serveur donne à
// chaque ami un compte sans shell avec sa propre clé SSH, jamais root.


//) À RETENIR
/)/ - n'ouvre jamais le port 5959 sur Internet, ni dans ton routeur : il donne le contrôle du noeud.
// - ta clé et tes 30 mots : sur papier, hors ligne. personne n'a à te les demander.
// )- prototype jamais audité. les limites sont plus bas.
// )- un problème ? écris à blite@nksys.org, ou dis-le en privé à la personne qui t'a donné BLITE. voir [SECURITY.md](SECURITY.md).




## Dans le salon
Entrée envoie, Maj+Entrée change de ligne. « Copier le dernier message » et le clic droit copient le texte seul, sans nom ni heure,
sans retour final. Langue, une fois suffit — Windows : `py -3.12 blite.py lang=en` ; Linux/Kali : `python3 blite.py lang=en` ; `lang=fr` pour revenir. Les commandes : [COMMANDS.md](COMMANDS.md). La sécurité : [SECURITY.md](SECURITY.md). Les changements : [CHANGES.md](CHANGES.md).


| Salon | Places | Par message |
|---|---|---|
| À deux | 2 | environ 23 000 caractères |
| Entre amis | 32 | environ 31 000 caractères |
| Grand | 1000 | environ 650 caractères |

## Clé et mots
La clé Blake et les 30 mots viennent du même secret. La clé est chiffrée par ton mot de passe, puis scellée : puce TPM sous Windows et
Linux, Trousseau sous Mac. Sans puce, BLITE le dit et continue avec le mot de passe seul. Ordinateur brisé ou mot de passe oublié :
« Récupérer avec mes 30 mots ». Sans les mots ni l'ordinateur, le compte est perdu.
Si tu as créé un salon, garde aussi son invitation : avec tes 30 mots, elle te rend root sur un autre ordinateur.


## Limites, honnêtement
- **L'invitation est la clé du salon.** Qui l'a peut entrer, tout lire, et même effacer les messages des autres. À deux, elle ne sert
  qu'une fois ; vérifie avec `/controle` que c'est la bonne personne.
- **La clé du salon change après un kick ou un ban seulement quand le programme de root est ouvert.** Voir [SECURITY.md](SECURITY.md).
- Pas de confidentialité persistante : qui obtient ta clé Blake et l'invitation peut lire ce qui reste dans le salon.
- Les messages restent un temps sur le réseau Veilid, chiffrés. Chaque personne garde ses 20 derniers. `/quitter` retire les tiens,
  pas des écrans des autres.
- BLAKE3 sert aux clés, codes et contrôles. Ce n'est pas un chiffrement : les messages passent par ChaCha20-Poly1305, les signatures par Ed25519.
- La clé n'est pas « dans » la puce : la puce garde le secret qui l'ouvre. Un logiciel malveillant dans ta session voit tout.
- Le courriel est vérifié seulement si tu fournis une boîte d'envoi. Cette vérification est faite par ton ordinateur : elle ne prouve rien aux autres.
- 1000 personnes : c'est la limite du format. Essayé pour vrai à deux seulement. Un message prend de 1 à 6 s, parfois 20 s en grand salon.


## Essayé, pas essayé
- ✅ Vraie puce TPM sous Windows 11 ; installation sous Windows et Linux ; Windows et Linux se parlent dans les trois genres de salon, par deux
  nœuds Veilid sur le même ordinateur.
- ✅ Sur un seul nœud Veilid : kick et changement de clé, `/summon`, `/beacon`, à trois au plus. `/ban`, `/terminate`, `/coup` et `/postuler` : réseau simulé seulement.
- ✅ Un tunnel SSH (WIN2VEILID) qui atteint l'API locale d'un nœud sur serveur, côté serveur, le 25 décembre 2026.
- ❌ Deux ordinateurs différents ; Mac ; l'envoi d'un vrai courriel ; un vrai chat par un tunnel.
- ❌ iPhone et Android : BLITE ne peut pas y rouler.


`test_blite.py` : essais, avec le Python de l'environnement de BLITE. `--reseau` ajoute la conversation par le vrai nœud.
`--bytecode` fabrique `dist/blite-312.pyc`, sans source. Il marche seulement avec la même version de Python, et il se décompile :
ça décourage la curiosité, ça ne protège aucun secret (il n'y en a pas dedans). Pour des amis, `blite.py` est mieux : ils peuvent le lire.


## Roadmap — invitation valide pour x entrées

*Plan seulement, à concevoir : rien de ceci n'est codé.* Idée de l'opérateur, 2026-12-27. Aujourd'hui, une
invitation de salon amis ou grand peut être réutilisée sans limite par qui la possède. Prévu : root fixe un
**quota configurable** à la création de l'invitation (1, 5, 10 ou x entrées), une **expiration** facultative, et
peut la **révoquer** en tout temps par un ordre signé. Chaque entrée admise est comptée dans le registre signé —
root voit les entrées utilisées et restantes ; le compteur n'est jamais public et ne révèle ni la liste ni le
nombre de membres. Admissions numérotées et anti-rejeu. Limite honnête : tant que l'invitation contient le secret
du salon, un BLITE modifié qui la possède peut ignorer le quota ; la borne devient réelle seulement combinée au
changement de clé quand le quota est épuisé, expiré ou révoqué. Publié sur la roadmap du site (FR/EN) le même jour.


## Roadmap — minage collectif vers un portefeuille public

*Plan seulement, à concevoir : rien de ceci n'est codé, aucun code de minage n'existe dans BLITE.* Idée de
l'opérateur, 2026-12-27. Les volontaires pourraient mettre en commun une partie de la capacité de leur
machine, le résultat versé dans un **portefeuille public transparent** — un pot commun pour la cause, pas un
revenu personnel. **Opt-in explicite, éteint par défaut**, par appareil ; aucun minage caché, jamais (ce
serait du cryptojacking). Chaque volontaire choisit ce qu'il **sacrifie — CPU, RAM et/ou VRAM** — avec des
**limites réglables** (pourcentage ou nombre de cœurs, plafond de RAM, plafond de VRAM, horaires permis,
secteur seulement ou batterie aussi), un **arrêt d'urgence toujours visible** (fermer BLITE arrête tout), et
des **seuils de chaleur** avec ralentissement automatique puis arrêt, plus un avertissement honnête sur le
coût d'électricité et l'usure avant l'activation. Les contributions s'additionnent dans le portefeuille
public, dont l'adresse et les entrées/sorties sont vérifiables par tout le monde, avec registre signé des
contributions et des dépenses. **Jamais les portefeuilles personnels** : BLITE ne touche jamais aux
portefeuilles, clés ou fonds personnels des membres ; seul le pot public reçoit, selon des règles de
gouvernance affichées d'avance. Bloqué, honnêtement : comme `/sacrifice` (étape 7), ceci attend les
vérifications légales et fiscales — organisme responsable du portefeuille public, fiscalité, valeurs
mobilières, électricité, conditions d'utilisation — avant tout code. Rentabilité non promise. Publié sur la
roadmap du site (FR/EN) le même jour.


## Licence
Licence publique générale GNU v2 — voir [LICENSE](LICENSE).


)$)!) N I K 0 ! )N)K)S)E)C).)L)O)L)! :) 
