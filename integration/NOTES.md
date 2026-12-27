# Intégration (gardé pour plus tard)

## Fait
- `sonde_veilid.py` : mesure d'un registre Veilid de 1000 places (24 déc. 2026). Écrire 0,4 s, relire 0,3 s, inspecter 512 places 0,4 s,
  mais 11 s pour une plage vide. Taille par place = 1 Mo / nombre de places.
- `maquette-index.html` : la maquette de départ de Niko.

## FANTÔME
Pas intégré. BLITE est personnel, à part. Il partage seulement le nœud local et ignore les messages des autres programmes.
À l'intégration : garder des clés propres à BLITE, jamais celles de FANTÔME.

## LoRa d'urgence (`VeilidLite-LoRa`), prochaine étape
Point de branchement : `Salon` ne connaît que `connecter, preparer, ouvrir, versions, lire, ecrire, fermer, signales, reveil`, et avec des rôles
`lire_registre, ecrire_registre, ordres_signales` (plus `lire_case, versions_cases, ecrire_case` pour `/beacon`). LoRa ne peut pas s'y brancher tel quel :
une trame fait 255 octets au plus, sans registre partagé, et les longs messages n'y sont pas réalisés. Donc un mode à part :
- court message seulement, compressé par `veilidlite.text`, envoyé par `Node.send`, reçu par `Node.receive`, sur l'identité LoRa de la personne ;
- bouton « Urgence (radio) » visible quand Veilid ne répond plus, jamais de bascule en silence : la radio porte loin et n'est pas anonyme ;
- toujours écrit : « Ne remplace pas le 911 ».
Aucune carte radio sur ce PC : tout résultat sera « simulé ». Le dossier LoRa a des changements en cours d'une autre session ; attendre qu'ils soient consignés.

## win2veilid : Windows sans WSL, par un tunnel SSH vers un nœud sur serveur
`lisezmoi.txt`, partie 4. BLITE ne change pas : il parle toujours à `127.0.0.1:5959`. Pas encore essayé.
Qui a le tunnel **contrôle le nœud** (arrêt compris). Donc un nœud réservé à BLITE, jamais celui de FANTÔME, et un compte sans terminal, dans `sshd_config` :

    Match User COMPTE
        AllowTcpForwarding local
        PermitOpen 127.0.0.1:5959
        PermitTTY no
        X11Forwarding no
        AllowAgentForwarding no
        ForceCommand /bin/false

Une clé SSH par ami, pour pouvoir en retirer une. Sur ce PC, 5959 est déjà pris par le nœud local : essayer avec
`-L 127.0.0.1:5960:127.0.0.1:5959` et `BLITE_NOEUD2=5960`, `test_blite.py --reseau Reseau.test_duo`.
