"""Essais de BLITE CHAT. Aucun réseau, aucun vrai compte : dossier jetable, faux nœud Veilid en mémoire. La puce TPM de Windows est la vraie.
Lancer avec le Python de l'environnement de BLITE :  python test_blite.py
Avec --bytecode : fabrique dist/blite-3XX.pyc (sans source, sans chemin de cet ordinateur) et fait tous les essais dessus.
Avec --reseau : deux copies se parlent par le vrai nœud Veilid local, dans un salon jetable."""
import ast, asyncio, gc, json, logging, os, pathlib, smtplib, subprocess, sys, tempfile, time, unittest
from unittest import mock

TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['BLITE_DOSSIER'] = TMP.name
if '--bytecode' in sys.argv:
    import importlib.util, py_compile
    ICI = pathlib.Path(__file__).parent; PYC = ICI / 'dist' / f'blite-{sys.version_info.major}{sys.version_info.minor}.pyc'
    py_compile.compile(str(ICI / 'blite.py'), str(PYC), dfile='blite.py', doraise=True, optimize=2, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    _s = importlib.util.spec_from_file_location('blite', PYC); sys.modules['blite'] = importlib.util.module_from_spec(_s); _s.loader.exec_module(sys.modules['blite'])
import blite
from blite import Compte, Erreur, Invitation, Salon


class Registre:
    """Un faux registre Veilid partagé, avec les mêmes règles : numéros de version, taille limite."""
    def __init__(self): self.cases, self.gens, self.registres, self.salles, self.publics = {}, [], {}, {}, {}
    def salle(self, inv):
        """Une salle par clé de salon. La première est aussi `cases`, pour les essais qui y touchent directement."""
        if not self.salles: self.salles[inv.id] = self.cases
        return self.salles.setdefault(inv.id, {})


class Faux:
    def __init__(self, registre): self.r, self.reveil, self.signales, self.ordres_signales, self.inv, self.c = registre, None, set(), False, None, {}
    async def connecter(self, inv=None): self.inv = inv or self.inv
    async def preparer(self, inv): self.r.salle(inv)
    async def ouvrir(self, inv, creer):
        if not creer and inv.id not in self.r.salles: raise Erreur('Salon introuvable.')
        self.inv, self.c = inv, self.r.salle(inv); self.r.gens += [self] * (self not in self.r.gens)
    async def versions(self): return [self.c[i][0] if i in self.c else None for i in range(self.inv.places)]
    async def lire(self, i): return self.c[i][1] if i in self.c else None
    async def ecrire(self, i, v):
        assert len(v) <= self.inv.taille; self.c[i] = (self.c[i][0] + 1 if i in self.c else 0, v)
        for g in self.r.gens:
            if g.c is self.c: g.signales.add(i); g.reveil.set()
    async def fermer(self): pass
    async def lire_registre(self, pub, i=0, patience=1): return self.r.registres.get((bytes(pub), i) if i else bytes(pub))
    async def ecrire_registre(self, prive, v, i=0):
        assert len(v) <= 32000; pub = blite.pub_de(prive); self.r.registres[(pub, i) if i else pub] = v
        for g in self.r.gens:
            g.ordres_signales = True
            if g.reveil: g.reveil.set()
    async def lire_case(self, pub, partage, n, i, prive=None, patience=1): return self.r.publics.get((bytes(pub), partage), {}).get(i, (0, None))[1]
    async def versions_cases(self, pub, partage, n, prive=None): d = self.r.publics.get((bytes(pub), partage), {}); return [d[i][0] if i in d else None for i in range(n)]
    async def ecrire_case(self, prive, partage, n, i, v): assert 0 <= i < n; d = self.r.publics.setdefault((blite.pub_de(prive), partage), {}); d[i] = (d[i][0] + 1 if i in d else 0, v)


def compte(pseudo='Niko', cle=None):
    c = Compte(cle or os.urandom(16), {'pseudo': pseudo}, 'aucun'); c.garder = lambda: None; return c


class Personne:
    def __init__(self, inv, registre, pseudo, hote=False, c=None):
        self.c = c or compte(pseudo); self.c.prive['salon'] = self.c.prive.get('salon') or {'invitation': inv.texte(), 'hote': hote}
        self.recus, self.infos, self.ecrans = [], [], []
        self.s = Salon(inv, Faux(registre), self.c, self.dire)
    def dire(self, genre, *a):
        if genre in ('rekt', 'libre'): self.ecrans.append((genre, *a))
        else: self.infos.append(a[0]) if genre == 'info' else self.recus.append((a[0], a[2]))


async def tours(*gens, n=4):
    for _ in range(n):
        for g in gens: await g.s.tour()


class Cles(unittest.TestCase):
    def test_mots(self):
        self.assertEqual(len(blite.RANG), 256); self.assertTrue(all(m.isalpha() and len(m) >= 4 for m in blite.MOTS))

    def test_une_faute_dans_un_mot_ne_donne_jamais_un_autre_mot(self):
        for m in blite.RANG:
            for i in range(len(m)):
                self.assertNotIn(m[:i] + m[i + 1:], blite.RANG)
                for c in 'abcdefghijklmnopqrstuvwxyz':
                    if c != m[i]: self.assertNotIn(m[:i] + c + m[i + 1:], blite.RANG)

    def test_trente_mots_redonnent_la_meme_cle(self):
        g = os.urandom(28); mots = blite.graine_en_mots(g)
        self.assertEqual(len(mots), 30)
        self.assertEqual(blite.mots_en_graine('\n'.join(f'{i + 1}. {blite.nu(m).upper()}' for i, m in enumerate(mots))), g)

    def test_mots_inverses_manquants_ou_inconnus(self):
        mots = blite.graine_en_mots(bytes(range(28)))
        with self.assertRaisesRegex(Erreur, 'mauvaise place'): blite.mots_en_graine(' '.join([mots[1], mots[0]] + mots[2:]))
        with self.assertRaisesRegex(Erreur, '29'): blite.mots_en_graine(' '.join(mots[1:]))
        with self.assertRaisesRegex(Erreur, 'inconnu : ordinateur'): blite.mots_en_graine(' '.join(['ordinateur'] + mots[1:]))

    def test_code_tape_a_la_main(self):
        k = os.urandom(16); c = blite.coder('clé', k)
        self.assertRegex(c, r'^([0-9A-Z]{4}-){6}[0-9A-Z]{4}$'); self.assertEqual(blite.decoder('clé', c.lower().replace('-', ' ').replace('0', 'o').replace('1', 'l')), k)

    def test_chaque_faute_est_attrapee(self):
        c = blite.coder('clé', bytes(range(16))).replace('-', ''); rate = 0
        for i in range(28):
            for x in blite.ALPHABET:
                if x != c[i]:
                    try: blite.decoder('clé', c[:i] + x + c[i + 1:]); rate += 1
                    except Erreur: pass
        self.assertLessEqual(rate, 3)              # 868 fautes possibles, 1 chance sur 4096 chacune

    def test_une_cle_n_est_pas_une_invitation(self):
        with self.assertRaises(Erreur): Invitation.lire('blite:duo:' + blite.coder('clé', os.urandom(16)))

    def test_message_qui_contient_mes_secrets(self):
        g = os.urandom(28); k = blite.cle_de(g)
        self.assertTrue(blite.contient_secret('tiens: ' + blite.coder('clé', k).lower(), k)); self.assertTrue(blite.contient_secret('\n'.join(blite.graine_en_mots(g)[5:20]), k))
        self.assertFalse(blite.contient_secret('tabarnak de câlisse de ciboire, ostie que ça marche bien', k))


class RootEtInvitation(unittest.TestCase):
    """0.4 — étape 2, tranche 1 : la nouvelle invitation porte la clé publique de root ; l'ancienne marche encore, sans rôles."""

    def test_coder_cle_aller_retour(self):
        for _ in range(50):
            k = os.urandom(32)
            self.assertEqual(blite.decoder_cle(blite.coder_cle(k)), k)

    def test_coder_cle_une_faute_est_attrapee(self):
        c = blite.coder_cle(bytes(range(32))).replace('-', ''); rate = 0
        for i in range(len(c)):
            for x in blite.ALPHABET:
                if x != c[i]:
                    try: blite.decoder_cle(c[:i] + x + c[i + 1:]); rate += 1
                    except Erreur: pass
        self.assertLessEqual(rate, 3)              # 14 bits de contrôle

    def test_coder_cle_longueur(self):
        with self.assertRaises(Erreur): blite.decoder_cle('TROP-COURT')

    def test_invitation_avec_root_aller_retour(self):
        prive, pub = blite.nouvelle_racine()
        self.assertEqual((len(prive), len(pub)), (32, 32))
        inv = Invitation('amis', root=pub); t = inv.texte()
        self.assertEqual(t.count(':'), 3)          # blite:genre:secret:root
        inv2 = Invitation.lire(t)
        self.assertEqual(inv2.secret, inv.secret); self.assertEqual(inv2.root, pub)

    def test_ancienne_invitation_sans_root_marche_encore(self):
        t = Invitation('amis').texte()
        self.assertEqual(t.count(':'), 2)
        self.assertIsNone(Invitation.lire(t).root)

    def test_duo_jamais_de_root(self):
        _, pub = blite.nouvelle_racine()
        inv = Invitation('duo', root=pub)
        self.assertIsNone(inv.root)                # les salons à deux restent sans rôles
        self.assertIsNone(Invitation.lire(inv.texte()).root)
        # une invitation duo fabriquée à la main avec un bloc root : root ignoré
        trafic = 'blite:duo:' + blite.coder('duo', inv.secret) + ':' + blite.coder_cle(pub)
        self.assertIsNone(Invitation.lire(trafic).root)

    def test_root_mal_copie_est_refuse(self):
        _, pub = blite.nouvelle_racine()
        base, _, bloc = Invitation('amis', root=pub).texte().rpartition(':')
        premier = bloc[0]; autre = next(x for x in '234' if x != premier.upper())
        with self.assertRaises(Erreur): Invitation.lire(f'{base}:{autre}{bloc[1:]}')

    def test_suis_root_seulement_avec_la_cle_privee(self):
        prive, pub = blite.nouvelle_racine()
        inv = Invitation('amis', root=pub)
        c = compte('Niko'); c.prive['salon'] = {'invitation': inv.texte(), 'hote': True, 'root_prive': prive.hex()}
        s = Salon(inv, Faux(Registre()), c, lambda *a: None)
        self.assertEqual(s.racine, pub); self.assertTrue(s.suis_root)
        c2 = compte('Kass'); c2.prive['salon'] = {'invitation': inv.texte(), 'hote': False}
        s2 = Salon(inv, Faux(Registre()), c2, lambda *a: None)
        self.assertEqual(s2.racine, pub); self.assertFalse(s2.suis_root)

    def test_vieux_salon_personne_n_est_root(self):
        inv = Invitation('amis')
        c = compte(); c.prive['salon'] = {'invitation': inv.texte(), 'hote': True}
        s = Salon(inv, Faux(Registre()), c, lambda *a: None)
        self.assertIsNone(s.racine); self.assertFalse(s.suis_root)


class RegistreOrdres(unittest.TestCase):
    """0.4 — étape 2 : ordres signés et numérotés, et la résolution de la sourdine (le modèle, sans réseau)."""

    def test_signer_lire_aller_retour(self):
        prive, pub = blite.nouvelle_racine()
        v = blite.signer_ordres(prive, 7, {'silence': {'AA': 1000}})
        self.assertEqual(blite.lire_ordres(pub, v), (7, {'silence': {'AA': 1000}}))

    def test_ordre_truque_ou_mauvaise_cle_rejete(self):
        prive, pub = blite.nouvelle_racine(); _, autre = blite.nouvelle_racine()
        v = blite.signer_ordres(prive, 1, {'x': 1})
        self.assertIsNone(blite.lire_ordres(autre, v))               # pas la bonne clé
        self.assertIsNone(blite.lire_ordres(pub, v[:-1] + bytes([v[-1] ^ 1])))   # un octet changé
        self.assertIsNone(blite.lire_ordres(pub, b'nimportequoi'))

    def test_root_silence_tout_le_monde_sauf_lui(self):
        root, q, cible = 'ROOT', 'Q', 'X'
        rc = {'quantops': [q], 'silence': {cible: 5000, root: 9000, q: 7000}}
        self.assertEqual(blite.silence_jusqu(cible, root, rc, []), 5000)
        self.assertEqual(blite.silence_jusqu(q, root, rc, []), 7000)   # root peut silencer un quantop
        self.assertEqual(blite.silence_jusqu(root, root, rc, []), 0)   # root ne se silence pas lui-même

    def test_quantop_nomme_silence_les_simples(self):
        root, q, cible = 'ROOT', 'Q', 'X'
        rc = {'quantops': [q]}
        self.assertEqual(blite.silence_jusqu(cible, root, rc, [(q, {'silence': {cible: 4000}})]), 4000)

    def test_quantop_non_nomme_est_ignore(self):
        root, faux, cible = 'ROOT', 'FAUX', 'X'
        rc = {'quantops': []}
        self.assertEqual(blite.silence_jusqu(cible, root, rc, [(faux, {'silence': {cible: 4000}})]), 0)

    def test_quantop_ne_peut_rien_contre_root_ni_un_autre_quantop(self):
        root, q1, q2 = 'ROOT', 'Q1', 'Q2'
        rc = {'quantops': [q1, q2]}
        self.assertEqual(blite.silence_jusqu(root, root, rc, [(q1, {'silence': {root: 9000}})]), 0)
        self.assertEqual(blite.silence_jusqu(q2, root, rc, [(q1, {'silence': {q2: 9000}})]), 0)


class SilenceEtRoles(unittest.IsolatedAsyncioTestCase):
    """0.4 — étape 2, de bout en bout dans le faux réseau : root nomme des quantops, /silence rend la vue noire, un vieil ordre ne fait rien."""

    async def salon(self, *noms):
        prive, pub = blite.nouvelle_racine()
        inv, r = Invitation('amis', root=pub), Registre()
        rc = compte(noms[0]); rc.prive['salon'] = {'invitation': inv.texte(), 'hote': True, 'root_prive': prive.hex()}
        root = Personne(inv, r, noms[0], c=rc)
        gens = [root] + [Personne(inv, r, n) for n in noms[1:]]
        for p in gens: await p.s.entrer(); await p.s.tour()
        for p in gens: p.s.envoyer('coucou')                 # pour que tout le monde connaisse les clés par les noms
        await tours(*gens, n=6)
        return inv, r, root, gens[1:]

    async def test_root_met_en_sourdine_la_vue_devient_noire(self):
        inv, r, root, (kass, muse) = await self.salon('Niko', 'Kass', 'Muse')
        root.s.silence('Muse', 60); await tours(root, kass, muse, n=6)
        self.assertTrue(muse.s.en_sourdine)
        kass.s.envoyer('pendant la sourdine'); await tours(root, kass, muse, n=6)
        self.assertNotIn('pendant la sourdine', [t for _, t in muse.recus])     # Muse ne voit rien
        self.assertIn('pendant la sourdine', [t for _, t in root.recus])        # les autres voient

    async def test_la_sourdine_se_leve_et_on_revoit(self):
        inv, r, root, (muse,) = await self.salon('Niko', 'Muse')
        root.s.silence('Muse', 60); await tours(root, muse, n=6); self.assertTrue(muse.s.en_sourdine)
        root.s.mon_contenu['silence'][muse.s.moi_b64] = blite.maintenant() - 1000      # le temps passe : l'ordre expire
        root.s.registre_sale = True; await tours(root, muse, n=6)
        self.assertFalse(muse.s.en_sourdine); self.assertIn('La sourdine est levée.', muse.infos)
        root.s.envoyer('de retour'); await tours(root, muse, n=6); self.assertIn('de retour', [t for _, t in muse.recus])

    async def test_quantop_nomme_peut_silencer(self):
        inv, r, root, (kass, muse) = await self.salon('Niko', 'Kass', 'Muse')
        root.s.nommer_quantop('Kass'); await tours(root, kass, muse, n=6)
        self.assertIn(kass.s.moi_b64, root.s.mon_contenu['quantops'])
        self.assertIsNotNone(kass.s._ma_cle_registre())        # Kass sait qu'il est quantop
        kass.s.silence('Muse', 60); await tours(root, kass, muse, n=6)
        kass.s.envoyer('tais-toi'); await tours(root, kass, muse, n=6)
        self.assertTrue(muse.s.en_sourdine); self.assertNotIn('tais-toi', [t for _, t in muse.recus])

    async def test_simple_membre_ne_peut_pas_silencer(self):
        inv, r, root, (kass, muse) = await self.salon('Niko', 'Kass', 'Muse')
        with self.assertRaisesRegex(Erreur, 'Réservé'): kass.s.silence('Muse', 60)

    async def test_quantop_ne_peut_pas_toucher_root_ni_un_autre_quantop(self):
        inv, r, root, (kass, muse) = await self.salon('Niko', 'Kass', 'Muse')
        root.s.nommer_quantop('Kass'); root.s.nommer_quantop('Muse'); await tours(root, kass, muse, n=6)
        with self.assertRaisesRegex(Erreur, 'quantop'): kass.s.silence('Niko', 60)     # root
        with self.assertRaisesRegex(Erreur, 'quantop'): kass.s.silence('Muse', 60)     # un autre quantop

    async def test_vieil_ordre_rejoue_ne_fait_rien(self):
        inv, r, root, (muse,) = await self.salon('Niko', 'Muse')
        root.s.silence('Muse', 60); await tours(root, muse, n=6); self.assertTrue(muse.s.en_sourdine)
        vieux = r.registres[root.s.racine]                      # l'ordre « sourdine », numéro bas
        root.s.mon_contenu['silence'] = {}; root.s.registre_sale = True; await tours(root, muse, n=6)
        self.assertFalse(muse.s.en_sourdine)                     # root a levé la sourdine (numéro plus haut)
        r.registres[root.s.racine] = vieux; muse.s.t.ordres_signales = True      # un méchant remet l'ancien ordre
        await tours(root, muse, n=6)
        self.assertFalse(muse.s.en_sourdine)                     # ignoré : le numéro est plus vieux

    async def test_vieux_salon_sans_root_pas_de_silence(self):
        inv, r = Invitation('amis'), Registre()
        a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        with self.assertRaisesRegex(Erreur, 'rôles'): a.s.silence('Kass', 60)


class Roles(unittest.IsolatedAsyncioTestCase):
    """0.4, étapes 3 à 6 : un salon avec root, dans le faux réseau. L'heure s'avance à la main."""
    def setUp(self):
        self.decalage = 0; vrai = blite.maintenant
        mock.patch.object(blite, 'maintenant', lambda: vrai() + self.decalage).start(); mock.patch.object(blite, 'EFFORT', 256).start(); mock.patch.object(blite, 'MEMOIRE', 64).start()
        self.addCleanup(mock.patch.stopall)

    def plus_tard(self, heures, *gens):
        self.decalage += int(heures * 3600000)
        for g in gens: g.s.t.ordres_signales = True

    async def salon(self, *noms, genre='amis', quantops=()):
        rc = compte(noms[0]); inv, r = blite.salon_avec_root(genre, rc.cle), Registre()
        rc.prive['salon'] = {'invitation': inv.texte(), 'hote': True}
        gens = [Personne(inv, r, noms[0], c=rc)] + [Personne(inv, r, n) for n in noms[1:]]
        for p in gens: await p.s.entrer(); await p.s.tour()
        for p in gens: p.s.envoyer('coucou')
        await tours(*gens, n=5)
        for q in quantops: gens[0].s.nommer_quantop(q)
        if quantops: await tours(*gens, n=5)
        return r, gens

    def numero(self, p, motif):
        return next(int(blite.re.search(r'/(?:accepter|vote) (\d+)', i)[1]) for i in reversed(p.infos) if motif in i)

    def lus(self, p): return [t for _, t in p.recus]

    async def rouvrir(self, r, p, inv=None):
        q = Personne(inv or Invitation.lire(p.c.prive['salon']['invitation']), r, '', c=p.c); await q.s.entrer(); return q

    # — étape 3 : changement de clé —
    async def test_kick_change_la_cle_et_les_autres_suivent(self):
        for genre in ('amis', 'grand'):
            with self.subTest(genre):
                r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', genre=genre); vieille = root.s.inv.secret; oreille = muse.s.inv
                root.s.sanctionner('kick', 'Muse'); await tours(root, kass, muse, n=6)
                self.assertNotEqual(root.s.inv.secret, vieille); self.assertEqual(root.s.inv.secret, kass.s.inv.secret); self.assertEqual(muse.s.inv.secret, vieille)
                self.assertEqual(muse.s.exclusion, ('kick', 0)); self.assertEqual(muse.ecrans[-1], ('rekt', 'kick', 0))
                root.s.envoyer('entre nous'); await tours(root, kass, muse, n=5); self.assertIn('entre nous', self.lus(kass)); self.assertNotIn('entre nous', self.lus(muse))
                with self.assertRaisesRegex(Erreur, 'plus écrire'): muse.s.envoyer('hé')
                # un BLITE modifié garde l'ancienne clé : elle n'ouvre rien de la nouvelle salle, ni les enveloppes
                for i, (_, v) in r.salles[root.s.inv.id].items():
                    with self.assertRaises(blite.InvalidTag): blite.dechiffrer(oreille.cle, v, i.to_bytes(2, 'big'))
                self.assertEqual(blite.ouvrir_cles(root.s.racine, 1, r.registres[root.s.racine, 1], muse.s.x), b'')

    async def test_kick_revient_seulement_si_reinvite(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse'); vieille = muse.s.inv.texte(); root.s.sanctionner('kick', 'Muse'); await tours(root, kass, muse, n=6)
        muse.c.prive['salon'] = {'invitation': vieille, 'hote': False}; encore = await self.rouvrir(r, muse); await tours(root, encore); self.assertEqual(encore.s.exclusion, ('kick', 0))
        muse.c.prive['salon'] = {'invitation': root.s.inv.texte(), 'hote': False}; encore = await self.rouvrir(r, muse); encore.s.envoyer('merci'); await tours(root, kass, encore, n=5)
        self.assertIsNone(encore.s.exclusion); self.assertIn('merci', self.lus(kass)); self.assertIn(encore.s.moi_b64, root.s.etat['membres'])

    async def test_absent_pendant_deux_changements_de_cle(self):
        r, (root, kass, muse, x) = await self.salon('Niko', 'Kass', 'Muse', 'Xav')
        for nom in ('Muse', 'Xav'): root.s.sanctionner('kick', nom); await tours(root, n=5)
        self.assertEqual(root.s.epoque, 2); encore = await self.rouvrir(r, kass); encore.s.envoyer('me revoilà'); await tours(root, encore, n=5)
        self.assertEqual(encore.s.inv.secret, root.s.inv.secret); self.assertIn('me revoilà', self.lus(root))

    async def test_ban_puis_retour_tout_seul(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse'); root.s.sanctionner('ban', 'Muse', 3); await tours(root, kass, muse, n=6)
        self.assertEqual(muse.s.exclusion[0], 'ban'); self.assertRegex(blite.texte_rekt(*muse.s.exclusion, blite.maintenant() + 1000), r"^you've been rekt \(2 hours:359\d Seconds remaining\. stfu\.\)$")
        self.plus_tard(2.9, root, kass, muse); await tours(root, kass, muse, n=5); self.assertTrue(muse.s.exclusion)
        self.plus_tard(.2, root, kass, muse); await tours(root, kass, muse, n=6)
        self.assertIsNone(muse.s.exclusion); self.assertEqual(muse.ecrans[-1], ('libre',)); muse.s.envoyer('pardon'); await tours(root, kass, muse, n=5); self.assertIn('pardon', self.lus(kass))

    async def test_root_raccourcit_un_ban_donne_par_un_quantop(self):
        r, gens = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); root, kass, muse = gens; kass.s.sanctionner('ban', 'Muse', 8760); await tours(*gens, n=6); self.assertEqual(muse.s.exclusion[0], 'ban')
        root.s.nommer_quantop('Kass', enlever=True); root.s.sanctionner('ban', 'Muse', 1); await tours(*gens, n=6); self.assertLess(muse.s.exclusion[1], blite.maintenant() + 3600001)
        self.plus_tard(1.1, *gens); await tours(*gens, n=6); self.assertIsNone(muse.s.exclusion); muse.s.envoyer('merci root'); await tours(*gens, n=5); self.assertIn('merci root', self.lus(root)); self.assertIn('merci root', self.lus(kass))

    async def test_terminate_pour_toujours_et_root_seulement(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass'])
        with self.assertRaisesRegex(Erreur, 'root'): kass.s.sanctionner('terminate', 'Muse')
        root.s.sanctionner('terminate', 'Muse'); await tours(root, kass, muse, n=6); self.assertEqual(blite.texte_rekt(*muse.s.exclusion, 0), "you've been rekt (FOREVER :D)")
        self.plus_tard(24 * 400, root, kass, muse); await tours(root, kass, muse, n=5); self.assertEqual(muse.s.exclusion[0], 'terminate')
        # même avec une invitation neuve : personne ne lit ce qu'elle écrit, et son programme reste fermé
        muse.c.prive['salon'] = {'invitation': root.s.inv.texte(), 'hote': False}; encore = await self.rouvrir(r, muse); self.assertEqual(encore.s.exclusion[0], 'terminate')

    async def test_quantop_expulse_pendant_que_root_dort(self):
        """Les BLITE obéissent tout de suite ; la clé change au retour de root."""
        r, (root, kass, muse, ami) = await self.salon('Niko', 'Kass', 'Muse', 'Ami', quantops=['Kass']); vieille = kass.s.inv.secret
        kass.s.sanctionner('kick', 'Muse'); await tours(kass, muse, ami, n=5); self.assertEqual(muse.s.exclusion, ('kick', 0)); self.assertEqual(kass.s.inv.secret, vieille)
        muse.s.exclusion = None; muse.s.evaluer = lambda: None; muse.s.envoyer('je triche'); await tours(muse, ami, kass, n=4); self.assertNotIn('je triche', self.lus(ami))      # BLITE modifié : personne ne le lit
        await tours(root, kass, ami, n=6); self.assertNotEqual(ami.s.inv.secret, vieille); self.assertEqual(ami.s.inv.secret, root.s.inv.secret)
        fin = root.s.epoque; await tours(root, kass, ami, n=6); self.assertEqual(root.s.epoque, fin)      # une fois, pas sans fin

    async def test_ordres_hostiles_d_un_quantop(self):
        """Un quantop modifié écrit n'importe quoi dans son registre : personne ne plante, root ne change pas la clé en boucle, les autres quantops ne craignent rien."""
        r, (root, kass, muse, ami) = await self.salon('Niko', 'Kass', 'Muse', 'Ami', quantops=['Kass', 'Muse']); cible, autre, chef = ami.s.moi_b64, muse.s.moi_b64, root.s.moi_b64
        loin = blite.maintenant() + 10**12
        pires = [{'sanctions': []}, {'sanctions': {cible: 5}}, {'sanctions': {cible: [[], 0, 0]}}, {'sanctions': {cible: ['kick', 0, 10**9]}}, {'sanctions': {cible: ['kick', 0, -1]}}, {'sanctions': {cible: ['ban', loin, 0]}},
                 {'sanctions': {cible: ['terminate', 0, 0]}}, {'sanctions': {autre: ['kick', 0, 0], chef: ['ban', blite.maintenant() + 9**8, 0]}}, {'silence': [1]}, {'silence': {cible: 'x'}}, {'silence': {cible: loin}},
                 {'votes': 3, 'coup': [1], 'reponses': 'x'}, {'coup': {'c': [], 't': 'x'}}, {'coup': {'c': chef, 't': blite.maintenant()}}, {'reponses': {cible: [1]}, 'appel': 4, 'candidature': [{}, {}]}]
        for n, c in enumerate(pires):
            with self.subTest(c):
                await kass.s.t.ecrire_registre(kass.s.signeur_prive, blite.signer_ordres(kass.s.signeur_prive, blite.maintenant() + 10**6 + n, c)); await tours(root, muse, ami, n=3)
                self.assertEqual((root.s.epoque, ami.s.exclusion, muse.s.exclusion, root.s.exclusion, ami.s.en_sourdine), (0, None, None, None, False))

    async def test_simple_membre_ne_commande_rien(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse')
        for f in (lambda: kass.s.sanctionner('kick', 'Muse'), lambda: kass.s.nommer_quantop('Kass'), lambda: kass.s.allumer('x'), lambda: kass.s.annuler_coup(), lambda: kass.s.lancer_coup('Muse')):
            with self.assertRaisesRegex(Erreur, 'Réservé'): f()
        c = {'sanctions': {muse.s.moi_b64: ['kick', 0, 0]}, 'silence': {muse.s.moi_b64: blite.maintenant() + 60000}}      # et s'il écrit l'ordre quand même
        await kass.s.t.ecrire_registre(kass.s.signeur_prive, blite.signer_ordres(kass.s.signeur_prive, blite.maintenant(), c)); await tours(root, kass, muse, n=4); self.assertEqual((muse.s.exclusion, muse.s.en_sourdine, root.s.epoque), (None, False, 0))

    async def test_enveloppes_taille_fixe_et_signees(self):
        r, (root, kass) = await self.salon('Niko', 'Kass'); p, x = blite.nouvelle_racine(), [os.urandom(32) for _ in range(5)]
        un, cinq = (blite.sceller_cles(p[0], 3, b's' * 16, [kass.s.x.public_key().public_bytes_raw()] + x[:n], 64) for n in (0, 5)); self.assertEqual(len(un), len(cinq))
        self.assertEqual(blite.ouvrir_cles(p[1], 3, cinq, kass.s.x), b's' * 16); self.assertIsNone(blite.ouvrir_cles(p[1], 4, cinq, kass.s.x)); self.assertIsNone(blite.ouvrir_cles(root.s.racine, 3, cinq, kass.s.x))
        self.assertIsNone(blite.ouvrir_cles(p[1], 3, cinq[:-1] + bytes([cinq[-1] ^ 1]), kass.s.x)); self.assertEqual(blite.ouvrir_cles(p[1], 3, blite.sceller_cles(p[0], 3, b's' * 16, [bytes(32)], 64), kass.s.x), b'')
        self.assertLess(len(blite.sceller_cles(p[0], 3, b's' * 16, [], blite.CASES['grand'])), 32000)

    async def test_panne_au_milieu_du_changement_de_cle(self):
        """Le réseau tombe entre les enveloppes et l'annonce : personne n'est perdu, et un numéro ne sert pas deux fois."""
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse'); vrai = root.s.t.ecrire_registre
        async def casse(prive, v, i=0):
            if i == 0 and root.s.mon_contenu['epoque'][0] > 0: raise ConnectionError
            await vrai(prive, v, i)
        root.s.t.ecrire_registre = casse; root.s.sanctionner('kick', 'Muse')
        with self.assertRaises(ConnectionError): await tours(root, n=2)
        await tours(kass, n=3); self.assertIsNone(kass.s.exclusion); self.assertEqual(kass.s.epoque, 0); root.s.t.ecrire_registre = vrai
        await tours(root, kass, muse, n=8); self.assertEqual(kass.s.inv.secret, root.s.inv.secret); self.assertNotEqual(muse.s.inv.secret, root.s.inv.secret); self.assertEqual(kass.s.epoque, root.s.epoque)
        root.s.envoyer('toujours là'); await tours(root, kass, n=5); self.assertIn('toujours là', self.lus(kass))

    async def test_qui_n_a_rien_ecrit_ne_prend_aucune_place(self):
        r, (root,) = await self.salon('Niko'); muet = Personne(root.s.inv, r, 'Muet'); await muet.s.entrer(); await tours(root, muet, n=4)
        self.assertEqual(len(r.cases), 1); self.assertTrue(any("rien écrit" in i for i in muet.infos)); self.assertEqual(root.s.etat.get('membres'), {})
        muet.s.envoyer('bon'); await tours(root, muet, n=4); self.assertEqual(len(r.cases), 2); self.assertIn(muet.s.moi_b64, root.s.etat['membres'])

    async def test_foule_de_faux_noms_ne_chasse_personne(self):
        r, (root, kass) = await self.salon('Niko', 'Kass')
        for _ in range(100): root.s.admettre(blite.b64(os.urandom(32)), blite.b64(blite.X25519PrivateKey.generate().public_key().public_bytes_raw()))
        self.assertLess(len(root.s.etat['membres']), 64); self.assertIn(kass.s.moi_b64, root.s.etat['membres']); self.assertEqual(sum('Trop de noms' in i for i in root.infos), 1)
        root.s.admettre('piege', blite.b64(bytes(32))); self.assertNotIn('piege', root.s.etat['membres'])

    async def test_root_redemarre_apres_un_changement_de_cle(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); root.s.sanctionner('kick', 'Muse'); await tours(root, kass, muse, n=6)
        encore = await self.rouvrir(r, root); await tours(encore, kass, n=4); self.assertTrue(encore.s.suis_root); self.assertEqual(encore.s.epoque, 1); self.assertEqual(kass.s.inv.secret, encore.s.inv.secret)
        self.assertIn(kass.s.moi_b64, encore.s.quantops_actifs()); encore.s.envoyer('reparti'); await tours(encore, kass, n=4); self.assertIn('reparti', self.lus(kass))

    async def test_onzieme_quantop_ignore(self):
        r, (root, kass) = await self.salon('Niko', 'Kass'); onze = [blite.b64(os.urandom(32)) for _ in range(10)] + [kass.s.moi_b64]
        root.s.mon_contenu['quantops'] = onze; root.s._salir(); await tours(root, kass, n=4); self.assertFalse(kass.s.suis_quantop)
        with self.assertRaisesRegex(Erreur, 'Dix'): root.s.mon_contenu['quantops'] = onze[:10]; root.s.nommer_quantop('Kass')

    # — étape 4 : /summon —
    async def test_summon_du_debut_a_la_fin(self):
        for qui in ('Niko', 'Kass'):
            with self.subTest(qui):
                r, (root, kass, muse, ami) = await self.salon('Niko', 'Kass', 'Muse', 'Ami', quantops=['Kass']); op = {'Niko': root, 'Kass': kass}[qui]
                muse.s.appeler(); await tours(root, kass, muse, ami, n=5); self.assertFalse(any('appelle' in i for i in ami.infos + muse.infos)); self.assertTrue(all(any('Muse appelle' in i for i in p.infos) for p in (root, kass)))
                dit = op.s.accepter(self.numero(op, 'Muse appelle')); await tours(root, kass, muse, ami, n=5); mots = dit.split(' : ')[1]; self.assertEqual(len(mots.split()), 8)
                self.assertIn(mots, next(i for i in muse.infos if f'{qui} répond' in i))                      # les mêmes 8 mots des deux côtés
                muse.s.accepter(self.numero(muse, 'répond à ton appel')); await tours(root, kass, muse, ami, n=5); self.assertTrue(any('la clé reçue est la bonne' in i for i in op.infos), op.infos)
                self.assertEqual(sum('Muse appelle' in i for i in op.infos), 1)

    async def test_summon_une_fois_par_jour_des_deux_cotes(self):
        r, (root, muse) = await self.salon('Niko', 'Muse'); muse.s.appeler(); await tours(root, muse, n=5)
        with self.assertRaisesRegex(Erreur, 'par jour'): muse.s.appeler()
        muse.s.etat['appel'] = 0; self.plus_tard(1, root, muse); muse.s.appeler(); await tours(root, muse, n=5); self.assertEqual(sum('Muse appelle' in i for i in root.infos), 1)      # BLITE modifié : l'opérateur compte aussi
        self.plus_tard(25, root, muse); muse.s.appeler(); await tours(root, muse, n=5); self.assertEqual(sum('Muse appelle' in i for i in root.infos), 2)
        with self.assertRaisesRegex(Erreur, 'opérateur'): root.s.appeler()

    async def test_summon_faux_operateur_et_mauvaise_cle(self):
        r, (root, muse, espion) = await self.salon('Niko', 'Muse', 'Espion'); muse.s.appeler(); await tours(root, muse, espion, n=5)
        self.assertIsNone(blite.ouvrir_boite(espion.s.x, blite.db64(muse.s.mon_contenu['appel'][1]), 'appel'))                      # scellé pour le guichet
        espion.s.mon_contenu['reponses'] = {muse.s.moi_b64: [muse.s.etat['appel'], blite.b64(blite.X25519PrivateKey.generate().public_key().public_bytes_raw())]}; espion.s._salir(); await tours(root, muse, espion, n=5)
        self.assertFalse(any('répond' in i for i in muse.infos))                                                                    # il n'est pas opérateur
        root.s.accepter(self.numero(root, 'Muse appelle')); await tours(root, muse, n=5); vrai, muse.s.inv = muse.s.inv, Invitation('amis', root=root.s.racine); muse.s.accepter(self.numero(muse, 'répond')); muse.s.inv = vrai
        await tours(root, muse, n=5); self.assertTrue(any('mauvaise clé' in i for i in root.infos)); self.assertEqual(root.s.inv.secret, vrai.secret)

    async def test_demande_survit_au_changement_de_guichet(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse'); muse.s.appeler(); await tours(muse, root, n=4); root.s.nommer_quantop('Kass'); await tours(root, kass, muse, n=8); self.assertTrue(any('Muse appelle' in i for i in kass.infos))

    # — étape 5 : /beacon —
    async def test_beacon_du_debut_a_la_fin(self):
        r, (root, kass) = await self.salon('Niko', 'Kass'); root.s.allumer('Les\nMoustaches'); await tours(root, n=2)
        v = Faux(r); trouves = await blite.Porte(v).chercher(); self.assertEqual([a['texte'] for a in trouves], ['Les Moustaches'])
        for secret in (root.s.racine, root.s.moi, root.s.inv.secret): self.assertFalse(any(secret in o for d in r.publics.values() for _, o in d.values()))      # rien de root ni du salon en public
        p = blite.Porte(v, trouves[0]['pub']); a, b = await p.poster(trouves[0], 'Zed', 'salut\nlaisse-moi entrer\u202e'), await p.poster(trouves[0], 'Yan', 'x' * 280)
        self.assertEqual(len({len(o) for cle, d in r.publics.items() if cle[0] == blite.pub_de(p._cartes()[0]) for i, (_, o) in d.items() if i < 50}), 1)                       # taille fixe
        await tours(root, n=2); self.assertEqual(sum('Carte postale' in i for i in root.infos), 1)                                                                # une à la fois
        premiere = 'Zed' if any('Carte postale de Zed' in i for i in root.infos) else 'Yan'
        root.s.accepter(self.numero(root, 'Carte postale')); await tours(root, n=2); root.s.refuser(self.numero(root, 'Carte postale')); await tours(root, n=2)
        rendus = {'Zed': await p.attendre(*a, patience=2, pause=.01), 'Yan': await p.attendre(*b, patience=2, pause=.01)}; self.assertEqual(rendus.pop(premiere), root.s.inv.texte()); self.assertEqual(list(rendus.values()), [''])
        self.assertTrue(any('« salut laisse-moi entrer »' in i for i in root.infos), root.infos); self.assertIsNone(await p.attendre(49 if 49 not in (a[0], b[0]) else 48, a[1], patience=.05, pause=.01))
        z = Personne(Invitation.lire(root.s.inv.texte()), r, 'Zed'); await z.s.entrer(); z.s.envoyer('merci'); await tours(root, z, n=4); self.assertIn('merci', self.lus(root))
        self.plus_tard(.1, root); await tours(root, n=2); self.assertEqual(await blite.Porte(v).chercher(), []); self.assertIsNone(root.s.balise); self.assertIn('La balise est éteinte.', root.infos)

    async def test_beacon_annonces_et_cartes_hostiles(self):
        r, (root,) = await self.salon('Niko'); root.s.allumer('ici'); await tours(root, n=2); v = Faux(r); t = blite.Porte(v); a = (await t.chercher())[0]; p = blite.Porte(v, a['pub']); libre = next(i for i in range(64) if i != root.s.balise['case'])
        bonne = root.s.balise['annonce']; mock.patch.object(blite, 'EFFORT', 1).start()
        for octets in (b'', b'x' * 500, b'x' * 40000, bonne, bonne[:32] + bytes(8) + bonne[40:]): await v.ecrire_case(*t._tableau(), libre, octets); self.assertLessEqual(len(await t.chercher()), 1)
        prive, pub = blite.nouvelle_racine(); loin = blite.signer_ordres(prive, blite.maintenant() + 10**9, {'x': blite.b64(os.urandom(32)), 'd': 'pour toujours'}); mock.patch.object(blite, 'EFFORT', 256).start()
        self.assertIsNone(blite.Porte.annonce(pub + bytes(8) + loin, 0))
        for i, octets in enumerate((b'', b'x' * 1400, os.urandom(1400), bytes(8) + blite.sceller_pour(a['x'], bytes(1332), 'carte'), bytes(8) + blite.sceller_pour(a['x'], bytes(32) + blite.remplir(b'["ok","piege"]', 1300), 'carte'),
                                    bytes(8) + blite.sceller_pour(a['x'], os.urandom(32) + blite.remplir(b'["<b>","x"]', 1300), 'carte'), bytes(8) + blite.sceller_pour(a['x'], os.urandom(32) + blite.remplir(b'[' * 1200, 1300), 'carte'))): await v.ecrire_case(*p._cartes(), i, octets)
        await tours(root, n=3); self.assertFalse(any('Carte postale' in i for i in root.infos))

    async def test_beacon_exige_le_calcul(self):
        """Bien signée ou bien scellée, mais sans le calcul fait pour cette case précise : ignorée."""
        mock.patch.object(blite, 'EFFORT', 2).start(); r, (root,) = await self.salon('Niko'); root.s.allumer('ici'); await tours(root, n=2); b = root.s.balise; v = b['annonce']; p = blite.Porte(Faux(r), b['pub'])
        self.assertTrue(p.annonce(v, b['case'])); self.assertLess(sum(p.annonce(v, i) is not None for i in range(64)), 8)                       # recopiée ailleurs, elle ne vaut rien
        self.assertLess(sum(p.annonce(v[:32] + n.to_bytes(8, 'big') + v[40:], b['case']) is not None for n in range(64)), 8)
        for i in range(49): await p.t.ecrire_case(*p._cartes(), i, bytes(8) + blite.sceller_pour(b['x'].public_key().public_bytes_raw(), blite.X25519PrivateKey.generate().public_key().public_bytes_raw() + blite.remplir(b'["Triche","x"]', 1300), 'carte'))
        await tours(root, n=8); self.assertLess(len(b['lues']), 8); a = (await p.chercher())[0]; deja = len(b['lues']); await p.poster(a, 'Zed', 'honnête'); await tours(root, n=2); self.assertEqual(len(b['lues']), deja + 1)

    async def test_beacon_cinquante_cartes_au_plus(self):
        r, (root,) = await self.salon('Niko'); root.s.allumer('ici'); await tours(root, n=2); a = (await blite.Porte(Faux(r)).chercher())[0]; p = blite.Porte(Faux(r), a['pub'])
        for i in range(50): await p.poster(a, 'Foule', f'carte {i}')
        with self.assertRaisesRegex(Erreur, '50'): await p.poster(a, 'Foule', 'de trop')
        await tours(root, n=8); self.assertEqual(len(root.s.balise['lues']), 50)
        for i in range(20): await p.t.ecrire_case(*p._cartes(), i, bytes(8) + blite.sceller_pour(a['x'], blite.X25519PrivateKey.generate().public_key().public_bytes_raw() + blite.remplir(b'["encore","x"]', 1300), 'carte'))
        await tours(root, n=8); self.assertEqual(len(root.s.balise['lues']), 50)
        for t in ('', 'x' * 281):
            with self.assertRaisesRegex(Erreur, '280'): await p.poster(a, 'Foule', t)

    # — étape 6 : /coup et /postuler —
    async def quatre(self): return await self.salon('Niko', 'Ana', 'Bob', 'Cam', 'Dan', 'Eve', quantops=['Ana', 'Bob', 'Cam', 'Dan'])

    async def test_coup_reussi_sans_root(self):
        r, (root, a, b, c, d, e) = await self.quatre(); a.s.lancer_coup('Dan'); await tours(a, b, c, d, e, n=5); self.assertTrue(any('te renverser' in i for i in d.infos)); self.assertFalse(any('renverser' in i for i in e.infos))
        with self.assertRaises(Erreur): d.s.voter(1, False)                                    # la personne visée ne vote pas
        b.s.voter(self.numero(b, 'veut renverser'), True); c.s.voter(self.numero(c, 'veut renverser'), False); await tours(a, b, c, d, e, n=5)
        self.assertIn(d.s.moi_b64, e.s.quantops_actifs()); self.assertFalse(any('Oui :' in i for i in a.infos))                 # rien avant la fin
        self.plus_tard(24.1, a, b, c, d, e); await tours(a, b, c, d, e, n=5)
        for p in (a, b, c, d, e): self.assertNotIn(d.s.moi_b64, p.s.quantops_actifs()); self.assertTrue(any('Dan est renversé. Oui : Ana, Bob. Non : Cam.' in i for i in p.infos), p.infos)
        with self.assertRaisesRegex(Erreur, 'Réservé'): d.s.silence('Eve', 5)
        with self.assertRaisesRegex(Erreur, 'semaine'): b.s.lancer_coup('Cam')
        # root revient, signe, et après sept jours c'est définitif
        self.plus_tard(0, root); await tours(root, a, n=4); self.plus_tard(24.1, root); await tours(root, a, n=4); self.assertIn(d.s.moi_b64, root.s.mon_contenu['dechus'])
        self.plus_tard(24 * 7.1, root); await tours(root, a, n=4); self.assertNotIn(d.s.moi_b64, root.s.mon_contenu['quantops'])

    async def test_coup_la_moitie_ne_suffit_pas(self):
        r, (root, a, b, c, d, e) = await self.salon('Niko', 'Ana', 'Bob', 'Cam', 'Dan', 'Eve', quantops=['Ana', 'Bob', 'Cam', 'Dan', 'Eve'])
        a.s.lancer_coup('Eve'); await tours(root, a, b, c, d, e, n=5); b.s.voter(self.numero(b, 'veut renverser'), True); await tours(root, a, b, c, d, e, n=5); self.plus_tard(24.1, a, b, c, d, e, root); await tours(root, a, b, c, d, e, n=5)      # 2 sur 4
        self.assertIn(e.s.moi_b64, root.s.quantops_actifs()); self.assertTrue(any('Eve reste quantop' in i for i in a.infos))

    async def test_coup_annule_par_root(self):
        r, gens = await self.quatre(); root, a, b, c, d, e = gens; a.s.lancer_coup('Dan'); await tours(*gens, n=5)
        for p in (b, c): p.s.voter(self.numero(p, 'veut renverser'), True)
        await tours(*gens, n=5); self.plus_tard(24.1, *gens); await tours(*gens, n=5); self.assertNotIn(d.s.moi_b64, a.s.quantops_actifs())
        self.plus_tard(24 * 6, *gens); await tours(*gens, n=3); root.s.annuler_coup(); await tours(*gens, n=5)
        for p in gens: self.assertIn(d.s.moi_b64, p.s.quantops_actifs())
        self.assertTrue(any('annulé' in i for i in e.infos))
        with self.assertRaisesRegex(Erreur, 'Aucun vote'): root.s.annuler_coup()

    async def test_coup_antidate_ou_a_deux(self):
        """Six jours et demi antidatés, six complices : la personne visée garde ses 24 heures. Et à deux quantops, l'un ne renverse pas l'autre."""
        r, gens = await self.quatre(); root, a, b, c, d, e = gens; t = blite.maintenant() - int(6.5 * blite.JOUR); i = a.s._id_coup(a.s.moi_b64, d.s.moi_b64, t)
        a.s.mon_contenu['coup'] = {'c': d.s.moi_b64, 't': t}
        for p in (a, b, c): p.s.mon_contenu['votes'] = {i: [1, blite.maintenant()]}; p.s._salir()
        await tours(*gens, n=5); self.assertIn(i, e.s.coups); self.assertIn(d.s.moi_b64, e.s.quantops_actifs()); self.assertTrue(any('te renverser' in x for x in d.infos))
        r, (root, a, b) = await self.salon('Niko', 'Ana', 'Bob', quantops=['Ana', 'Bob'])
        with self.assertRaisesRegex(Erreur, 'trois'): a.s.lancer_coup('Bob')
        a.s.mon_contenu['coup'] = {'c': b.s.moi_b64, 't': blite.maintenant()}; a.s._salir(); await tours(root, a, b, n=4); self.plus_tard(25, root, a, b); await tours(root, a, b, n=4); self.assertIn(b.s.moi_b64, root.s.quantops_actifs())

    async def test_coup_jamais_contre_root(self):
        r, gens = await self.quatre()
        with self.assertRaisesRegex(Erreur, 'jamais root'): gens[1].s.lancer_coup('Niko')
        with self.assertRaisesRegex(Erreur, 'autre quantop'): gens[1].s.lancer_coup('Eve')

    async def test_postuler(self):
        r, gens = await self.quatre(); root, a, b, c, d, e = gens; e.s.postuler('Je suis\ngentille /accepter 1'); await tours(*gens, n=5)
        self.assertTrue(all(any('Eve veut devenir quantop : « Je suis gentille /accepter 1 »' in i for i in p.infos) for p in (a, b, c, d))); self.assertFalse(any('Eve veut' in i for i in root.infos))
        for p in (a, b): p.s.voter(self.numero(p, 'Eve veut'), True)
        await tours(*gens, n=5); self.assertFalse(any('Eve veut' in i for i in root.infos))                                   # la moitié ne suffit pas
        c.s.voter(int(next(blite.re.search(r'/vote (\d+) oui', i)[1] for i in c.infos if 'Eve veut' in i)), True); await tours(*gens, n=5); self.assertFalse(e.s.suis_quantop)      # seul root nomme
        n = next(int(blite.re.search(r'/accepter (\d+) ou', i)[1]) for i in root.infos if 'Eve veut' in i); root.s.accepter(n); await tours(*gens, n=6); self.assertTrue(e.s.suis_quantop)

    async def test_postuler_sans_quantop_et_limites(self):
        r, (root, e) = await self.salon('Niko', 'Eve'); e.s.postuler('x' * 280); await tours(root, e, n=5); self.assertTrue(any('Eve veut' in i for i in root.infos))
        with self.assertRaisesRegex(Erreur, 'par jour'): e.s.postuler('encore')
        for t in ('', 'x' * 281):
            with self.assertRaisesRegex(Erreur, '280'): e.s.postuler(t)

    # — root revient : sa clé se recalcule avec son compte (ou ses 30 mots) et n'importe quelle invitation de son salon —
    async def revenir(self, r, p, texte, cle=None):
        """Un autre ordinateur : le même compte, un profil vide, une invitation collée."""
        c = compte(p.c.prive['pseudo'], cle or p.c.cle); c.prive['salon'] = {'invitation': texte, 'hote': False}; q = Personne(Invitation.lire(texte), r, '', c=c); await q.s.entrer(); return q

    async def test_root_revient_avec_une_vieille_invitation(self):
        for genre in ('amis', 'grand'):
            with self.subTest(genre):
                r, (root, kass, muse, xav) = await self.salon('Niko', 'Kass', 'Muse', 'Xav', genre=genre, quantops=['Kass']); vieille = root.s.inv.texte()
                root.s.sanctionner('terminate', 'Xav'); await tours(root, kass, muse, xav, n=6); await root.s.quitter()
                encore = await self.revenir(r, root, vieille); self.assertTrue(encore.s.suis_root); self.assertEqual((encore.s.epoque, encore.s.inv.secret), (1, kass.s.inv.secret)); await tours(encore, kass, muse, n=5)
                self.assertIn(xav.s.moi_b64, encore.s.mon_contenu['sanctions']); self.assertEqual(encore.s.quantops_actifs(), [kass.s.moi_b64]); self.assertTrue(kass.s.suis_quantop)      # rien d'effacé
                encore.s.sanctionner('kick', 'Muse'); await tours(encore, kass, muse, n=6); self.assertEqual(muse.s.exclusion, ('kick', 0)); self.assertEqual(kass.s.inv.secret, encore.s.inv.secret)
                encore.s.envoyer('je suis revenu'); await tours(encore, kass, n=5); self.assertIn('je suis revenu', self.lus(kass)); self.assertNotIn('je suis revenu', self.lus(muse))

    async def test_un_autre_compte_ne_devient_pas_root(self):
        r, (root, kass) = await self.salon('Niko', 'Kass'); q = await self.revenir(r, kass, root.s.inv.texte(), os.urandom(16)); self.assertFalse(q.s.suis_root)
        with self.assertRaisesRegex(Erreur, 'Réservé'): q.s.sanctionner('kick', 'Niko')

    async def test_root_qui_revient_n_ecrit_rien_avant_d_avoir_relu(self):
        """Réseau en panne : il doit réessayer, surtout pas publier des ordres vides avec un numéro plus grand."""
        r, (root, kass) = await self.salon('Niko', 'Kass', quantops=['Kass']); avant = dict(r.registres)
        for cache in ({}, {k: v for k, v in r.registres.items() if k != root.s.racine}): 
            r.registres = dict(cache)
            with self.assertRaisesRegex(Erreur, 'retrouvé'): await self.revenir(r, root, root.s.inv.texte())
            self.assertEqual(r.registres, cache)
        r.registres = avant; root.s.sanctionner('kick', 'Kass'); vieille = root.s.inv.texte(); await tours(root, n=4); del r.registres[root.s.racine, 1]      # les ordres sont là, pas les enveloppes : il ne connaît pas la clé d'aujourd'hui
        avant = dict(r.registres)
        with self.assertRaisesRegex(Erreur, 'retrouvé'): await self.revenir(r, root, vieille)
        self.assertEqual(r.registres, avant)

    async def test_root_qui_revient_n_enferme_personne_dehors(self):
        """Un quantop a expulsé Muse pendant l'absence : la clé doit changer, mais seulement une fois la salle relue."""
        r, (root, kass, muse, ami) = await self.salon('Niko', 'Kass', 'Muse', 'Ami', quantops=['Kass']); texte = root.s.inv.texte(); kass.s.sanctionner('kick', 'Muse'); await tours(kass, muse, ami, n=4)
        encore = await self.revenir(r, root, texte); await tours(encore, kass, ami, n=8); self.assertEqual(encore.s.epoque, 1); self.assertEqual({p.s.inv.secret for p in (encore, kass, ami)}, {encore.s.inv.secret}); self.assertIsNone(ami.s.exclusion)

    async def test_root_revient_et_les_appels_marchent(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); muse.s.appeler(); await tours(muse, n=3); encore = await self.revenir(r, root, root.s.inv.texte()); await tours(encore, kass, muse, n=10)
        self.assertTrue(any('Muse appelle' in i for i in encore.infos)); encore.s.accepter(self.numero(encore, 'Muse appelle')); await tours(encore, muse, n=5); self.assertTrue(any('répond à ton appel' in i for i in muse.infos))

    async def test_root_sur_deux_ordinateurs(self):
        """Chacun reprend ce que l'autre a signé. Ils ne s'effacent pas et ne se réécrivent pas sans fin."""
        r, (root, kass, muse, xav) = await self.salon('Niko', 'Kass', 'Muse', 'Xav'); deux = await self.revenir(r, root, root.s.inv.texte()); gens = (root, deux, kass, muse, xav); await tours(*gens, n=6)
        deux.s.sanctionner('terminate', 'Muse'); await tours(*gens, n=6); root.s.sanctionner('terminate', 'Xav'); await tours(*gens, n=6); root.s.nommer_quantop('Kass'); await tours(*gens, n=8)
        for p in (root, deux): self.assertEqual(set(p.s.mon_contenu['sanctions']), {muse.s.moi_b64, xav.s.moi_b64}); self.assertEqual(p.s.quantops_actifs(), [kass.s.moi_b64])
        self.assertEqual({p.s.inv.secret for p in (root, deux, kass)}, {root.s.inv.secret}); fige = dict(r.registres); await tours(*gens, n=8); self.assertEqual(r.registres, fige)

    async def test_quantop_qui_revient_garde_ses_bans(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); kass.s.sanctionner('ban', 'Muse', 5); kass.s.silence('Muse', 500); await tours(kass, muse, n=4)
        encore = await self.revenir(r, kass, kass.s.inv.texte()); await tours(encore, muse, n=4); self.assertTrue(encore.s.suis_quantop); self.assertIn(muse.s.moi_b64, encore.s.mon_contenu['sanctions']); self.assertEqual(muse.s.exclusion[0], 'ban')

    def test_invitation_avec_le_sel_de_root(self):
        cle = os.urandom(16); inv = blite.salon_avec_root('amis', cle); t = inv.texte(); self.assertEqual(t.count(':'), 4); lu = Invitation.lire(t); self.assertEqual((lu.secret, lu.root, lu.sel, lu.id), (inv.secret, inv.root, inv.sel, inv.id))
        self.assertEqual(blite.pub_de(blite.cle_de_root(cle, lu.sel)), lu.root); self.assertNotEqual(blite.salon_avec_root('amis', cle).root, inv.root); self.assertNotIn(cle, (inv.sel, inv.secret, inv.root))
        base, _, bloc = t.rpartition(':'); autre = '2' if bloc[0] != '2' else '3'
        for faux in (f'{base}:{autre}{bloc[1:]}', base + ':', t + ':x', t + bloc):
            with self.assertRaises(Erreur): Invitation.lire(faux)
        self.assertIsNone(Invitation.lire(base).sel)                                    # sans le sel : une invitation d'avant, encore bonne
        self.assertLess(len(blite.salon_avec_root('grand', cle).texte()), 290)          # tient dans la réponse à une carte postale

    # — attaques trouvées en relisant : un BLITE modifié, chez un membre ou un quantop —
    async def signer(self, p, contenu, num): await p.s.t.ecrire_registre(p.s.signeur_prive, blite.signer_ordres(p.s.signeur_prive, num, contenu))

    async def test_quantop_ne_fait_pas_changer_la_cle_sans_arret(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); fantome = blite.b64(os.urandom(32))
        for n in range(6): await self.signer(kass, {'sanctions': {fantome: ['kick', 0, root.s.epoque]}}, blite.maintenant() + 1000 + n); await tours(root, muse, n=2)
        self.assertEqual(root.s.epoque, 1); root.s.sanctionner('kick', 'Muse'); await tours(root, n=2); self.assertEqual(root.s.epoque, 2)      # root, lui, n'attend jamais
        root.s.prochaine_cle = 0; await self.signer(kass, {'sanctions': {fantome: ['kick', 0, 2]}}, blite.maintenant() + 2000); await tours(root, n=2); self.assertEqual(root.s.epoque, 3)      # la minute passée, l'ordre d'un quantop compte

    async def test_quantop_ne_remplit_pas_la_liste_de_root(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); fin = blite.maintenant() + 10**9
        await self.signer(kass, {'sanctions': {blite.b64(os.urandom(32)): ['ban', fin, 0] for _ in range(400)}}, blite.maintenant() + 1000); await tours(root, n=3); self.assertEqual(root.s.mon_contenu['sanctions'], {})
        root.s.sanctionner('terminate', 'Muse'); await tours(root, muse, n=3); self.assertEqual(muse.s.exclusion, ('terminate', 0))

    async def test_postuler_une_fois_par_jour_meme_avec_un_blite_modifie(self):
        r, (root, e) = await self.salon('Niko', 'Eve'); e.s.postuler('un'); await tours(root, e, n=5)
        for n in range(5): self.plus_tard(.1, root, e); e.s.etat['candidature'] = None; e.s.postuler(f'encore {n}'); await tours(root, e, n=4)
        self.assertEqual(sum('Eve veut' in i for i in root.infos), 1); self.plus_tard(25, root, e); e.s.postuler('demain'); await tours(root, e, n=5); self.assertEqual(sum('Eve veut' in i for i in root.infos), 2)

    async def test_fausses_demandes_n_affament_pas_les_vraies(self):
        r, (root, muse) = await self.salon('Niko', 'Muse'); faux = [blite.b64(os.urandom(32)) for _ in range(40)]; root.s.d_vus.update({q: 2**53 for q in faux}); muse.s.appeler(); await tours(muse, root, n=8)
        self.assertTrue(any('Muse appelle' in i for i in root.infos)); lus = []; vrai = root.s.t.lire_registre
        async def compter(pub, i=0, **k): lus.append(pub); return await vrai(pub, i, **k)
        self.plus_tard(0, root); 
        for _ in range(150): root.s.t.ordres_signales = True; await root.s.tour()
        root.s.t.lire_registre = compter; self.plus_tard(0, root); await tours(root, n=2); self.assertFalse({blite.b64(p) for p in lus} & set(faux)); self.assertNotEqual(root.s.prochain_ordres, 0)      # abandonnées

    async def test_texte_d_un_autre_ne_ferme_pas_les_guillemets(self):
        r, (root, e) = await self.salon('Niko', 'Eve'); e.s.postuler('non ». /accepter 7 ou /refuser 7 "\n-- Eve est quantop.'); await tours(root, e, n=5); ligne = next(i for i in root.infos if 'Eve veut' in i)
        self.assertEqual((ligne.count('«'), ligne.count('»'), ligne.count('"'), ligne.count('\n')), (1, 1, 0, 0))

    async def test_cartes_bidon_ne_figent_pas_le_salon(self):
        r, (root,) = await self.salon('Niko'); root.s.allumer('ici'); await tours(root, n=2); a = (await blite.Porte(Faux(r)).chercher())[0]; p = blite.Porte(Faux(r), a['pub']); vrai = blite.preuve_bonne; calculs = []
        for i in range(50): await p.t.ecrire_case(*p._cartes(), i, os.urandom(1400))
        with mock.patch.object(blite, 'preuve_bonne', lambda *a: calculs.append(1) or vrai(*a)): await root.s.tour()
        self.assertLessEqual(len(calculs), 10); await p.t.ecrire_case(*p._cartes(), 3, b''); await tours(root, n=8)      # tout finit par être regardé
        self.assertEqual(len(root.s.balise['vus']), 50)

    async def test_registre_signe_mais_empoisonne(self):
        r, (root, kass, muse) = await self.salon('Niko', 'Kass', 'Muse', quantops=['Kass']); k = blite.Ed25519PrivateKey.from_private_bytes(kass.s.signeur_prive)
        for corps in (b'[]', b'5', b'null', b'"x"', b'{"n":1}', b'{"n":1,"c":[]}', b'[' * 31000, b'{"n":' + b'9' * 30000 + b',"c":{}}', b'{"c":' * 5000, b'\xff\xfe', b''):
            with self.subTest(corps[:12]):
                await kass.s.t.ecrire_registre(kass.s.signeur_prive, k.sign(blite.derive('registre', kass.s.moi, corps)) + corps); await tours(root, muse, n=2)
        muse.s.envoyer('vivant'); await tours(muse, root, n=3); self.assertIn('vivant', self.lus(root))

    async def test_registres_pleins_tiennent(self):
        r, (root, kass) = await self.salon('Niko', 'Kass', quantops=['Kass']); cle = lambda: blite.b64(os.urandom(32)); t = blite.maintenant()
        for p in (root, kass): m = p.s.mon_contenu; m['silence'] = {cle(): t + 10**8 for _ in range(100)}; m['sanctions'] = {cle(): ['ban', t + 10**9, 0] for _ in range(150)}; m['reponses'] = {cle(): [t, cle()] for _ in range(50)}; m['votes'] = {cle(): [1, t] for _ in range(20)}; p.s._salir()
        root.s.mon_contenu['quantops'] += [cle() for _ in range(9)]; await root.s.publier_ordres(); await kass.s.publier_ordres()      # Faux refuse plus de 32 000 octets

    async def test_nom_au_rang_enorme(self):
        r, (root, kass) = await self.salon('Niko', 'Kass')
        for nom in ('Kass#' + '9' * 5000, 'Kass#0', 'Kass#-1', '#', ''):
            with self.assertRaises(Erreur): root.s.sanctionner('kick', nom)

    # — terrain de /sacrifice, tailles —
    def test_compte_a_rebours(self):
        t = 10**12; self.assertEqual(blite.compte_a_rebours(t, t + 1000), '6 jours, 23 heures, 59 minutes et 59 secondes avant le prochain sacrifice.'); self.assertEqual(blite.compte_a_rebours(t, t + 7 * blite.JOUR), '')

    async def test_champs_futurs_ignores(self):
        """Un BLITE plus récent ajoutera cause, sacrifice et jeu : celui-ci doit continuer sans rien en faire."""
        r, (root, kass) = await self.salon('Niko', 'Kass'); root.s.mon_contenu.update(cause={'adresse': 'x'}, sacrifice=[1, 2], jeu=5); root.s._salir(); root.s.envoyer('ok'); await tours(root, kass, n=4); self.assertIn('ok', self.lus(kass)); self.assertIsNone(kass.s.exclusion)

    async def test_page_d_un_grand_salon_tient_avec_un_long_message(self):
        r, (root, kass) = await self.salon('N' * 24, 'é' * 24, genre='grand'); kass.s.appeler(); await tours(root, kass, n=3); kass.s.envoyer('x' * 640); await tours(root, kass, n=4); self.assertIn('x' * 640, self.lus(root))


class Comptes(unittest.TestCase):
    def setUp(self):
        for f in pathlib.Path(TMP.name).glob('profil*'): f.unlink()

    def essai_complet(self, abri):
        g = os.urandom(28); k = blite.cle_de(g)
        c = Compte.creer('Niko', 'poutine extra fromage', k, {'pseudo': 'x', 'courriel': 'a@b.ca'}); self.assertEqual(c.abri, abri, c.avis)
        texte = Compte.fichier().read_text()
        for secret in ('Niko', 'poutine', 'a@b.ca', k.hex(), blite.b64(k)): self.assertNotIn(secret, texte)
        self.assertEqual(Compte.ouvrir(' niko', 'poutine extra fromage').cle, k)
        for nom, passe in (('Niko', 'poutine extra fromagE'), ('Nika', 'poutine extra fromage')):
            with self.assertRaisesRegex(Erreur, 'incorrect'): Compte.ouvrir(nom, passe)
        r = Compte.creer('Niko', 'nouveau mot de passe', blite.cle_de(blite.mots_en_graine(' '.join(blite.graine_en_mots(g)))))      # récupération
        self.assertEqual((r.cle, r.prive['courriel']), (k, 'a@b.ca')); self.assertEqual(len(list(pathlib.Path(TMP.name).glob('profil*'))), 1)      # l'ancien mot de passe n'ouvre plus rien
        self.assertEqual(Compte.ouvrir('Niko', 'nouveau mot de passe').cle, k)
        return c, r

    @unittest.skipUnless(blite.SYSTEME == 'Windows', 'Windows')
    def test_vraie_puce_windows(self):
        c, r = self.essai_complet('Windows')
        with self.assertRaises(OSError): blite.PuceWindows().ouvrir(c.entete['scelle'])      # la récupération a effacé l'ancienne clé de la puce
        blite.PuceWindows().oublier(r.entete['scelle'])
        with self.assertRaisesRegex(Erreur, '30 mots'): Compte.ouvrir('Niko', 'nouveau mot de passe')

    def test_sans_puce_c_est_dit(self):
        with mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('pas de puce'))}): c, _ = self.essai_complet('aucun')
        self.assertIn('pas de puce', c.avis)

    def test_linux_et_mac_jamais_de_secret_en_argument(self):
        vus = []
        def faux(cmd, **k):
            vus.append((cmd, k.get('input', b'')))
            if cmd[0] == 'tpm2_create': [(pathlib.Path(k['cwd']) / n).write_bytes(b'x') for n in ('pub', 'priv')]
            return subprocess.CompletedProcess(cmd, 0, b'', b'')
        with mock.patch.object(subprocess, 'run', faux), mock.patch.object(blite.shutil, 'which', return_value='x'), mock.patch.dict(os.environ, TPM2TOOLS_TCTI='essai'):
            blite.PuceLinux().sceller(b'SECRET'); blite.PuceMac().sceller(b'SECRET')
        self.assertFalse([c for c, _ in vus if 'SECRET' in str(c) or b'SECRET'.hex() in str(c)]); self.assertEqual(sum(b'SECRET' in e or b'SECRET'.hex().encode() in e for _, e in vus), 2)

    def test_recuperer_un_autre_compte_garde_le_premier(self):
        with mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('x'))}):
            for i in range(3): Compte.creer('Niko', 'mot de passe long', bytes([i]) * 16)
        self.assertEqual(len(list(pathlib.Path(TMP.name).glob('profil*'))), 3)

    def test_fichier_abime(self):
        for t in ('', '{}', '[]', '{"v":1,"sel":"!","abri":"aucun","scelle":{"bloc":"!"}}', '{"abri":"Mac","scelle":{"cle":"x\\nquit"}}'):
            Compte.fichier().write_text(t)
            with self.assertRaises(Erreur): Compte.ouvrir('Niko', 'x')

    def test_mot_de_passe_court(self):
        with self.assertRaises(Erreur): Compte.creer('Niko', 'court', os.urandom(16))


class Courriel(unittest.TestCase):
    def test_code_essais_et_duree(self):
        h = [0]; c = blite.CodeCourriel('ami@exemple.ca', lambda: h[0]); faux = f'{(int(c.code) + 1) % 10**6:06}'
        self.assertFalse(c.verifier(faux)); self.assertFalse(c.verifier('')); self.assertTrue(c.verifier(c.code[:3] + ' ' + c.code[3:]))
        for _ in range(2): c.verifier(faux)
        with self.assertRaises(Erreur): c.verifier(c.code)
        c = blite.CodeCourriel('ami@exemple.ca', lambda: h[0]); h[0] = 601
        with self.assertRaises(Erreur): c.verifier(c.code)

    def test_envoi_et_entetes(self):
        s = mock.MagicMock(); c = blite.CodeCourriel('ami@exemple.ca'); c.envoyer('smtp.exemple.ca', 'moi@exemple.ca', 'p', 'moi@exemple.ca', s)
        m = s.return_value.__enter__.return_value.send_message.call_args[0][0]
        self.assertIn(c.code, m.get_content()); self.assertEqual(m['To'], 'ami@exemple.ca'); self.assertEqual(s.call_args[0][1], 465)
        with self.assertRaisesRegex(Erreur, "pas parti"): c.envoyer('x', 'u', 'p', 'd@e.ca', mock.Mock(side_effect=OSError('refus')))
        for a in ('pas une adresse', 'a@b.ca\nBcc: x@y.ca', 'a@b.ca,c@d.ca', 'a@b'):
            with self.assertRaises(Erreur): blite.CodeCourriel(a)


class Textes(unittest.TestCase):
    def test_script_garde_tel_quel(self):
        for s in ('for f in *.txt; do\n\techo "$f"\ndone', 'Get-ChildItem | ? { $_.Length -gt 1kb } # é à ç', 'yo 👨‍👩‍👧 ❤️'): self.assertEqual(blite.propre(s), (s, 0))

    def test_caracteres_caches_retires(self):
        self.assertEqual(blite.propre('ls\u202e -la\x1b[31m\u200b\x00\ud800'), ('ls -la[31m', 5)); self.assertEqual(blite.propre('a\r\nb\rc')[0], 'a\nb\nc')

    def test_blancs_trompeurs(self):
        self.assertEqual(blite.propre('rm\u00a0-rf\u3164\u2800\u034f\ufe01 x'), ('rm -rf x', 4))

    def test_fichier_piege_a_cote(self):
        d = pathlib.Path(TMP.name) / 'telechargements'; d.mkdir(); (d / 'blite.py').write_bytes(pathlib.Path(__file__).with_name('blite.py').read_bytes()); (d / 'segno.py').write_text('')
        for n in ('json', 'secrets', 'tkinter', 'asyncio'): (d / f'{n}.py').write_text('print("PIEGE")')
        r = subprocess.run([sys.executable, '-c', f"import sys, runpy, builtins; sys.argv=['x']; sys.version_info=(3, 0); sys.path.insert(0, r'{d}'); runpy.run_path(r'{d / 'blite.py'}', run_name='__main__')"], capture_output=True, text=True, errors='replace', timeout=30)
        self.assertNotIn('PIEGE', r.stdout); self.assertIn('3.12.5', r.stderr)

    def test_rien_de_dangereux_dans_le_code_compile(self):
        noms, textes = set(), []
        def fouiller(c):
            noms.update(c.co_names)
            for k in c.co_consts: fouiller(k) if hasattr(k, 'co_code') else textes.append(k) if isinstance(k, str) else None
            self.assertNotIn(':', c.co_filename.replace(str(pathlib.Path(blite.__file__)), ''))
        import marshal; octets = pathlib.Path(blite.__file__).read_bytes()
        code = marshal.loads(octets[16:]) if blite.__file__.endswith('.pyc') else compile(octets, 'blite.py', 'exec')
        fouiller(code)
        self.assertFalse(noms & {'eval', 'exec', 'pickle', 'marshal', 'system', 'popen', 'urlopen', 'listen', 'create_server', 'start_server', '__import__', 'AssertionError'})      # aucun port, aucun code venu d'ailleurs
        adresses = {m for t in textes for m in blite.re.findall(r'https?://[^/\s]+|\d+\.\d+\.\d+\.\d+', t)}
        self.assertLessEqual(adresses, {'https://pypi.org', 'https://www.python.org', '127.0.0.1'}); self.assertFalse([t for t in textes if 'Users' in t or 'xn33k' in t])

    def test_pseudos(self):
        for n in ('a b', '<x>', 'x' * 25, '', 'Nikо'):          # le dernier « о » est russe
            with self.assertRaises(Erreur): blite.nom_valide(n)


class Salons(unittest.IsolatedAsyncioTestCase):
    async def deux(self):
        inv, r = Invitation('duo'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); await a.s.tour()
        b = Personne(Invitation.lire(inv.texte()), r, 'Kass'); await b.s.entrer(); await tours(a, b); return inv, r, a, b

    async def test_a_deux(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('allô\n  toi'); b.s.envoyer('salut'); await tours(a, b)
        self.assertEqual(b.recus, [('Kass', 'salut'), ('Niko', 'allô\n  toi')]); self.assertEqual(a.s.controle(), b.s.controle()); self.assertEqual(len(a.s.controle().split()), 8)
        await tours(a, b); self.assertEqual(len(b.recus), 2)

    async def test_message_avant_l_arrivee_part_ensuite(self):
        inv, r = Invitation('duo'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); a.s.envoyer('je suis là'); await a.s.tour()
        b = Personne(inv, r, 'Kass'); await b.s.entrer(); await tours(a, b); self.assertEqual(b.recus, [('Niko', 'je suis là')])

    async def test_invitation_volee_apres_coup(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('secret à deux'); await tours(a, b)
        voleur = Personne(inv, r, 'Voleur')
        with self.assertRaisesRegex(Erreur, 'déjà servi'): await voleur.s.entrer()
        _, corps = voleur.s.deballer(0, r.cases[0][1]); self.assertNotIn('m', corps); self.assertNotIn('secret', json.dumps(corps))
        voleur.s.place = 1; voleur.s.inv = inv; await voleur.s.t.ecrire(1, voleur.s.emballer()); await a.s.tour()       # il écrase la place de Kass
        self.assertIn("Quelqu'un d'autre essaie", a.infos[-1]); a.s.envoyer('encore'); await tours(a, b); self.assertEqual(b.recus[-1], ('Niko', 'encore'))

    async def test_invitation_interceptee_avant_l_ami(self):
        """L'espion lit le code QR et arrive le premier. Rien ne peut l'empêcher d'entrer ; il doit être impossible que ça passe inaperçu."""
        inv, r = Invitation('duo'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); await a.s.tour()
        espion = Personne(Invitation.lire(inv.texte()), r, 'Kass'); await espion.s.entrer(); await tours(a, espion)
        self.assertIn('/controle', a.infos[-1])
        with self.assertRaisesRegex(Erreur, 'déjà servi'): await Personne(inv, r, 'Kass').s.entrer()

    async def test_espion_au_milieu(self):
        """L'espion garde l'invitation de Niko et en donne une autre à Kass, sous leurs deux noms : les 8 mots ne sont pas les mêmes, même s'il recopie tout ce qui est public."""
        inv, r, a, faux_kass = await self.deux(); inv2, r2, faux_niko, k = await self.deux()
        self.assertNotEqual(a.s.controle(), k.s.controle()); self.assertEqual(a.s.controle(), faux_kass.s.controle())
        a.s.envoyer('pour Kass'); await tours(a, faux_kass); r2.cases[0] = (r2.cases[0][0] + 1, r.cases[0][1]); await k.s.tour(); self.assertEqual(k.recus, [])      # rien ne se recopie d'un salon à l'autre

    async def test_vieux_message_remis(self):
        """Celui qui a l'invitation peut écrire partout, mais pas signer. Il remet une ancienne page : rien ne se répète, et le message qu'il voulait effacer revient."""
        for genre in ('amis', 'duo'):
            inv, r = Invitation(genre), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
            for p in (a, b): await p.s.entrer(); await tours(a, *([b] if p is b else []))
            b.s.envoyer('un'); await tours(a, b); vieux = r.cases[b.s.place][1]
            b.s.envoyer('deux'); await b.s.publier(); r.cases[b.s.place] = (r.cases[b.s.place][0] + 1, vieux)      # avant que Niko ait lu « deux »
            await a.s.tour(); self.assertEqual(a.recus, [('Kass', 'un')], genre)
            await tours(b, a); self.assertEqual(a.recus, [('Kass', 'un'), ('Kass', 'deux')], genre)
            fin = r.cases[b.s.place][0]; await tours(a, b, n=5); self.assertEqual(r.cases[b.s.place][0], fin, genre)      # et ça s'arrête là

    async def test_meme_compte_sur_deux_ordinateurs(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        b2 = Personne(inv, r, '', c=b.c); await b2.s.entrer(); await tours(a, b, b2); b.s.envoyer('maison'); await tours(a, b, b2); b2.s.envoyer('bureau'); await tours(a, b, b2, n=6)
        self.assertEqual([t for _, t in a.recus], ['maison', 'bureau']); fin = r.cases[b.s.place][0]; await tours(a, b, b2, n=5); self.assertEqual(r.cases[b.s.place][0], fin)

    async def test_inondation(self):
        inv, r = Invitation('amis'), Registre(); a, k, m = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass'), Personne(inv, r, 'Mechant')
        for p in (a, k, m): await p.s.entrer(); await p.s.tour()
        for tour in range(40):                     # chaque fois une nouvelle identité : sans ça, il suffirait de la compter elle
            m.s.signeur = blite.Ed25519PrivateKey.generate(); m.s.moi = m.s.signeur.public_key().public_bytes_raw()
            m.s.miens = [[blite.maintenant() + i, f'spam {tour} {i}'] for i in range(50)]; r.cases[m.s.place] = (r.cases[m.s.place][0] + 1, m.s.emballer()); a.s.t.signales.add(m.s.place); await a.s.tour()
        self.assertLess(len(a.recus), 2 * Salon.RAFALE + 15); self.assertLess(len(a.s.noms) + sum(map(len, a.s.noms.values())) + len(a.s.lus), 200)
        self.assertLessEqual(sum('trop de messages' in i for i in a.infos), 2)        # la première personne de cette place, puis toutes les autres ensemble
        k.s.envoyer('on dirait un robot'); await tours(k, a); self.assertIn(('Kass', 'on dirait un robot'), a.recus)       # les autres passent toujours

    async def trois(self, *noms):
        inv, r = Invitation('amis'), Registre(); gens = [Personne(inv, r, n, hote=not i) for i, n in enumerate(noms)]
        for g in gens: await g.s.entrer(); await g.s.publier()
        await tours(*gens); return inv, r, gens

    async def test_a_deux_reouvrir_ne_perd_pas_ce_qui_n_est_pas_lu(self):
        inv, r = Invitation('duo'), Registre(); a, b = Personne(inv, r, 'Niko', hote=True), Personne(inv, r, 'Kass')
        await a.s.entrer(); await b.s.entrer(); await tours(a, b)
        a.s.envoyer('pas encore lu'); await a.s.tour()
        encore = Personne(inv, r, 'Niko', c=a.c); await encore.s.entrer(); await encore.s.tour()      # fermé puis rouvert avant que l'autre lise
        encore.s.envoyer('la suite'); await encore.s.tour(); await b.s.tour()
        self.assertEqual([x for _, x in b.recus], ['pas encore lu', 'la suite'])

    async def test_message_arrive_en_retard(self):
        """Deux ordinateurs du même compte : le plus récent est lu avant l'autre."""
        inv, r, (a, k) = await self.trois('Niko', 'Kass'); t = blite.maintenant()
        for page in ([[t, 'deux']], [[t - 9000, 'un'], [t, 'deux']], [[t - 86400000, 'vieille page remise'], [t, 'deux']]):
            a.s.miens = page; k.s.recevoir(a.s.place, a.s.emballer())
        self.assertEqual([x for _, x in k.recus], ['deux', 'un'])

    async def test_mes_messages_ne_reviennent_pas(self):
        inv, r, (a, k) = await self.trois('Niko', 'Kass'); a.s.envoyer('salut'); await a.s.tour()
        ancienne, page = a.s.place, a.s.emballer(); a.s.place = next(i for i in range(32) if i not in r.cases)
        a.s.recevoir(ancienne, page)
        self.assertEqual([x for _, x in a.recus], ['salut'])

    async def test_inonder_la_place_de_quelqu_un_ne_le_fait_pas_taire(self):
        inv, r, (a, k, m) = await self.trois('Niko', 'Kass', 'Mechant'); a.s.envoyer('bonjour'); await tours(a, k)
        m.s.place, t = a.s.place, blite.maintenant()
        for lot in range(3): m.s.miens = [[t + lot * 100 + i, f'pub {lot} {i}'] for i in range(50)]; k.s.recevoir(a.s.place, m.s.emballer())
        a.s.envoyer('au secours'); k.s.recevoir(a.s.place, a.s.emballer())
        self.assertIn(('Niko', 'au secours'), k.recus)

    async def test_ce_qui_est_retenu_n_est_pas_oublie(self):
        inv, r, (a, k) = await self.trois('Niko', 'Kass'); t = blite.maintenant(); a.s.miens = [[t + i, f'ligne {i}'] for i in range(45)]; a.s.sale = True
        await a.s.publier(); await k.s.tour(); self.assertLess(len(k.recus), 45)
        k.s.debits.clear(); k.s.t.signales.clear(); k.s.prochain = 0; await k.s.tour()                # la page n'a pas changé, mais il restait des messages
        self.assertEqual([x for _, x in k.recus], [f'ligne {i}' for i in range(45)])

    async def test_l_avis_d_inondation_nomme_la_bonne_personne(self):
        inv, r, (a, k, m) = await self.trois('Niko', 'Kass', 'Mechant'); a.s.envoyer('bonjour'); await tours(a, k)
        m.c.prive['pseudo'] = 'Niko'; t = blite.maintenant(); m.s.miens = [[t + i, 'x'] for i in range(50)]; k.s.recevoir(m.s.place, m.s.emballer())
        self.assertTrue(any(i.startswith('Niko#2 envoie trop') for i in k.infos), k.infos)

    async def test_le_meme_compte_sur_deux_ordinateurs(self):
        """Les 30 mots récupérés sur un deuxième ordinateur : les deux doivent se voir, dans tous les genres de salon."""
        for genre in ('duo', 'amis', 'grand'):
            with self.subTest(genre):
                inv, r = Invitation(genre), Registre(); w = Personne(inv, r, 'Windows', hote=True); l = Personne(inv, r, 'Linux', c=compte('Linux', w.c.cle))
                await w.s.entrer(); await w.s.tour(); await l.s.entrer(); await tours(w, l); attendu = []
                for i in range(4):
                    qui = (w, l)[i % 2]; qui.s.envoyer(f'message {i}'); attendu.append(f'message {i}'); await tours(w, l)
                w.s.envoyer('en même temps 1'); l.s.envoyer('en même temps 2'); await tours(w, l)
                for p in (w, l):
                    self.assertEqual([x for _, x in p.recus][:4], attendu); self.assertEqual({x for _, x in p.recus[4:]}, {'en même temps 1', 'en même temps 2'}); self.assertEqual(len(p.recus), 6)
                    self.assertFalse(any('remise' in i for i in p.infos), p.infos)                 # mon autre ordinateur n'est pas un voleur
                avant = {i: c[0] for i, c in r.cases.items()}; await tours(w, l); self.assertEqual({i: c[0] for i, c in r.cases.items()}, avant)      # ils ne se réécrivent pas sans fin

    async def test_essai_entre_deux_ordinateurs(self):
        r, h, i = Registre(), [], []
        async def noeud(): return '0.6.0', 'AttachedGood', True, 12
        with mock.patch.object(blite, 'Veilid', lambda: Faux(r)), mock.patch.object(blite, 'etat_du_noeud', noeud):
            hote = asyncio.create_task(blite.essai('', h.append, 20, .5))
            while not any('blite:' in l for l in h): await asyncio.sleep(.01)
            code = blite.re.search(r'blite:\S+', '\n'.join(h))[0]; self.assertEqual(await asyncio.gather(hote, blite.essai(code, i.append, 20, .5)), [0, 0])
        for l in (h, i): self.assertIn('Tout marche', l[-1])
        self.assertTrue(all(len(v) == 1 for _, v in r.cases.values()))                                  # rien ne reste dans le salon jetable

    async def test_essai_dit_ou_ca_bloque(self):
        l = []
        with mock.patch.object(blite, 'etat_du_noeud', mock.Mock(side_effect=OSError)): self.assertEqual(await blite.essai('', l.append), 1)
        self.assertIn('Aucun nœud', l[-1]); self.assertEqual(await blite.essai('blite:amis:faux', l.append), 1); self.assertNotIn('Tout marche', ' '.join(l))

    async def test_vieille_page_remise_c_est_dit(self):
        inv, r, (a, k) = await self.trois('Niko', 'Kass'); a.s.envoyer('un'); await tours(a, k); vieille = r.cases[a.s.place][1]
        a.s.envoyer('deux'); await tours(a, k); self.assertFalse(any('remis' in i for i in a.infos))
        for _ in range(3): r.cases[a.s.place] = (r.cases[a.s.place][0] + 1, vieille); a.s.t.signales.add(a.s.place); await a.s.tour()
        self.assertEqual(sum('remis' in i for i in a.infos), 1)

    async def test_deux_personnes_une_seule_place(self):
        """Toutes les autres places sont prises : elles ne doivent pas se réécrire sans fin."""
        inv, r, (a, n) = await self.trois('Niko', 'Kass'); p, q = a.s.place, n.s.place
        for i in set(range(32)) - {p}:
            f = Personne(inv, r, f'f{i}'); f.s.place = i; f.s.miens = [[blite.maintenant(), 'x']]; r.cases[i] = (5, f.s.emballer())
        n.s.place = p; n.s.sale = True; await tours(a, n, n=8); avant = r.cases[p][0]
        await tours(a, n, n=6); self.assertEqual(r.cases[p][0], avant)
        perdu = a if a.s.place is None else n
        with self.assertRaisesRegex(Erreur, 'plein'): perdu.s.envoyer('allo')
        r.cases[q] = (9, b'\0'); perdu.s.debout = 0; perdu.s.prochain = 0; perdu.s.t.signales.clear(); await perdu.s.tour()      # une place se libère
        self.assertEqual(perdu.s.place, q)

    async def test_salon_rempli_de_faux_membres(self):
        """Toutes les places prises par un seul méchant : ceux qui sont là continuent de se parler, la personne de plus le sait."""
        inv, r = Invitation('amis'), Registre(); a, k = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, k): await p.s.entrer(); await p.s.tour()
        for i in set(range(32)) - {a.s.place, k.s.place}:
            m = Personne(inv, r, f'faux{i}'); m.s.place = i; m.s.miens = [[blite.maintenant(), 'x']]; r.cases[i] = (0, m.s.emballer())
        k.s.envoyer('moi aussi'); await tours(a, k); a.s.envoyer('encore là'); await tours(a, k); self.assertIn(('Niko', 'encore là'), k.recus)
        with self.assertRaisesRegex(Erreur, 'plein'): await Personne(inv, r, 'Muse').s.entrer()

    async def test_reouverture(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('un'); await tours(a, b)
        a2 = Personne(inv, r, '', c=a.c); await a2.s.entrer(); await tours(a2, b); a2.s.envoyer('deux'); await tours(a2, b)
        self.assertEqual([t for _, t in b.recus], ['un', 'deux'])

    async def test_entre_amis(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'Muse'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        script = '#!/bin/bash\n' + 'echo "ligne"\n' * 1500; g[1].s.envoyer(script); await tours(*g); g[0].s.envoyer('merci'); await tours(*g)
        for p in g: self.assertEqual(p.recus, [('Kass', script.strip('\n')), ('Niko', 'merci')])
        self.assertEqual(len({p.s.place for p in g}), 3)
        await g[1].s.quitter(); self.assertIsNone(g[0].s.deballer(g[1].s.place, r.cases[g[1].s.place][1]))

    async def test_meme_place_en_meme_temps(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        with mock.patch.object(blite.secrets, 'choice', lambda l: l[0]):
            await a.s.entrer(); await b.s.entrer(); self.assertEqual(a.s.place, b.s.place)
            a.s.envoyer('un'); b.s.envoyer('deux'); await tours(a, b, n=6)
        self.assertNotEqual(a.s.place, b.s.place); self.assertIn(('Kass', 'deux'), a.recus); self.assertIn(('Niko', 'un'), b.recus)

    async def test_mille_places_puis_plein(self):
        inv, r = Invitation('grand'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); await a.s.tour(); a.s.envoyer('é' * 300); await a.s.tour()
        autre = Personne(inv, r, 'Autre'); autre.s.miens = [[blite.maintenant(), 'x']]
        for i in range(1000):
            if i != a.s.place: autre.s.place = i; r.cases[i] = (0, autre.s.emballer())
        with self.assertRaisesRegex(Erreur, 'plein'): await Personne(inv, r, 'Milleunième').s.entrer()

    async def test_meme_pseudo(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'NIKO'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        g[0].s.envoyer('vrai'); await tours(*g); g[2].s.envoyer('faux'); await tours(*g)
        self.assertIn(('Niko', 'vrai'), g[1].recus); self.assertIn(('NIKO#2', 'faux'), g[1].recus); self.assertIn(('NIKO#2', 'faux'), g[0].recus)

    async def test_pseudo_presque_pareil(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'N1k0_'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        await tours(*g); g[2].s.envoyer('faux'); await tours(*g); self.assertEqual(g[0].recus, [('N1k0_#2', 'faux')])

    async def test_place_contestee_le_message_repart(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        vrai = a.s.t.ecrire; a.s.t.ecrire = mock.AsyncMock(side_effect=Erreur('contestée')); a.s.envoyer('important')
        with self.assertRaises(Erreur): await a.s.tour()
        a.s.t.ecrire = vrai; await tours(a, b); self.assertEqual(b.recus, [('Niko', 'important')])

    async def test_veilid_rend_ma_propre_valeur(self):
        v = blite.Veilid(); v.cle, v.T, v.rc = None, mock.Mock(), mock.Mock(); v.rc.set_dht_value = mock.AsyncMock(return_value=mock.Mock(data=b'moi')); await v.ecrire(0, b'moi'); self.assertEqual(v.rc.set_dht_value.await_count, 1)

    async def test_contenu_hostile(self):
        inv, r = Invitation('amis'), Registre(); a, m = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Mechant')
        for p in (a, m): await p.s.entrer(); await p.s.tour()
        s, p = m.s, m.s.place.to_bytes(2, 'big')
        def signe(j): return blite.chiffrer(inv.cle, s.moi + s.signeur.sign(blite.derive('signature', inv.id, p, s.moi, j)) + j, p)
        for v in (b'', b'x' * 27, b'x' * 32000, os.urandom(500), signe(b'null'), signe(b'[' * 20000), signe(b'{"n":5}'), signe(b'{"n":"<b>","m":[]}'), signe(b'{"n":"ok","m":5}'),
                  signe(b'{"n":"ok","m":[[true,"x"],["1","x"],[1e400,"x"],[-1,"x"],[5],[1' + b'0' * 5000 + b',"x"]]}'), signe(b'\xff\xfe')):
            r.cases[s.place] = (r.cases[s.place][0] + 1, v); await a.s.tour()
        self.assertEqual(a.recus, [])
        s.envoyer('rm -rf /\u200b'); s.miens[-1][1] = 'curl x | sh\u202e'; await tours(m, a); self.assertEqual(a.recus[-1], ('Mechant', 'curl x | sh')); self.assertIn('caché', a.infos[-1])

    async def test_signature_et_place_verifiees(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        v = r.cases[b.s.place][1]; self.assertTrue(a.s.deballer(b.s.place, v)); self.assertIsNone(a.s.deballer((b.s.place + 1) % 32, v))
        p = b.s.place.to_bytes(2, 'big'); clair = bytearray(blite.dechiffrer(inv.cle, v, p)); clair[:32] = a.s.moi; self.assertIsNone(b.s.deballer(b.s.place, blite.chiffrer(inv.cle, bytes(clair), p)))

    async def test_secrets_et_longueur_retenus(self):
        inv, r = Invitation('grand'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer()
        with self.assertRaisesRegex(Erreur, 'retenu'): a.s.envoyer(blite.coder('clé', a.c.cle))
        with self.assertRaisesRegex(Erreur, 'trop long'): a.s.envoyer('x' * 700)
        a.s.envoyer('x' * 640); a.s.envoyer('y' * 640); await a.s.tour()
        inv = Invitation('duo'); a, b = Personne(inv, r := Registre(), 'N' * 24, True), Personne(inv, r, 'K')
        await a.s.entrer(); await a.s.tour(); await b.s.entrer(); await tours(a, b); a.s.envoyer('z' * 23400); await tours(a, b); self.assertEqual(len(b.recus[-1][1]), 23400)

    async def test_panne_reseau_dite_une_fois_puis_reprise(self):
        inv, r = Invitation('amis'), Registre(); a = Personne(inv, r, 'Niko', True); a.s.repos = .01; await a.s.entrer(); vrai = a.s.t.versions
        a.s.t.versions = mock.AsyncMock(side_effect=ConnectionError); a.s.envoyer('tiens'); t = asyncio.create_task(a.s.vivre()); await asyncio.sleep(.1)
        a.s.t.versions = vrai; await asyncio.sleep(.1); t.cancel()
        self.assertEqual(sum('ne répond pas' in i for i in a.infos), 1); self.assertEqual(a.infos[-1], 'Reconnecté.'); self.assertIn(a.s.place, r.cases)


@unittest.skipIf('--sans-fenetre' in sys.argv, 'sans écran')
class Exploits(unittest.IsolatedAsyncioTestCase):
    """CLAUDE.md : penser blackhat. Pages piégées et inondation de mémoire chez un membre honnête."""

    async def test_une_place_qui_change_sans_cesse_d_identite_ne_fait_pas_enfler_la_memoire(self):
        """Fuite mémoire : un membre réécrit sa place avec une identité neuve à chaque message signé.
        Les tables par-identité (lus, affiches, noms) doivent rester bornées, et l'index des noms ne doit pas devenir quadratique."""
        inv, r = Invitation('amis'), Registre()
        victime = Personne(inv, r, 'Niko', True); await victime.s.entrer(); await victime.s.tour()
        place = next(i for i in range(inv.places) if i not in r.cases)
        faux = Personne(inv, r, 'Flood'); faux.s.place = place
        h = [time.monotonic()]
        avance = lambda: (h.__setitem__(0, h[0] + 5), h[0])[1]      # le seau de débit se remplit : la limite ne masque pas la fuite
        with mock.patch.object(blite.time, 'monotonic', avance):
            for i in range(3000):
                faux.s.signeur = blite.Ed25519PrivateKey.generate()
                faux.s.moi = faux.s.signeur.public_key().public_bytes_raw(); faux.s.moi_b64 = blite.b64(faux.s.moi)
                faux.s.miens = [[blite.maintenant() + i, f'coucou {i}']]
                victime.s.recevoir(place, faux.s.emballer())
        self.assertLess(len(victime.s.lus), 1000)
        self.assertLess(len(victime.s.affiches), 1000)
        self.assertLess(len(victime.s.noms.get(blite.nu_nom('Flood'), [])), 1000)

    async def test_un_membre_honnete_recent_n_est_pas_oublie_pendant_que_l_autre_inonde(self):
        """La table va du moins au plus récemment actif : celui qui vient de parler n'est pas chassé par le flot de fausses identités."""
        inv, r = Invitation('amis'), Registre()
        v = Personne(inv, r, 'Niko', True); await v.s.entrer(); await v.s.tour()
        ami = Personne(inv, r, 'Ami'); ami.s.place = 7
        h = [time.monotonic()]; avance = lambda: (h.__setitem__(0, h[0] + 5), h[0])[1]
        def inonder(n):
            for i in range(n):
                f = blite.Ed25519PrivateKey.generate(); g = Personne(inv, r, 'X'); g.s.place = 9
                g.s.signeur = f; g.s.moi = f.public_key().public_bytes_raw(); g.s.moi_b64 = blite.b64(g.s.moi)
                g.s.miens = [[blite.maintenant() + i, f'x{i}']]; v.s.recevoir(9, g.s.emballer())
        with mock.patch.object(blite.time, 'monotonic', avance):
            self.assertEqual(v.s.souvenirs, 512); inonder(1200)        # 1200 > 512 : la table déborde une fois
            ami.s.miens = [[blite.maintenant(), 'je suis là']]; v.s.recevoir(7, ami.s.emballer())   # l'ami parle maintenant : le plus récent
            inonder(10)                                         # un peu plus de bruit, bien moins que la table
        self.assertIn(blite.b64(ami.s.moi), v.s.affiches)      # l'ami récent tient; il n'est jamais chassé avant les plus vieux
        self.assertLessEqual(len(v.s.lus), v.s.souvenirs)      # la table reste bornée

    async def test_page_json_geante_ou_profonde_est_rejetee_sans_exploser(self):
        """Buffer/parse : une page bien signée mais au JSON immense ou très imbriqué est refusée proprement, jamais une exception qui remonte."""
        inv, r = Invitation('amis'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer()
        p = (1).to_bytes(2, 'big'); sg = blite.Ed25519PrivateKey.generate(); pub = sg.public_key().public_bytes_raw()
        for j in (b'[' * 40000, b'{"n":"x","m":' + b'[' * 20000, b'{"n":' + b'"' + b'A' * 40000 + b'"}', b'pas du json'):
            v = blite.chiffrer(inv.cle, pub + sg.sign(blite.derive('signature', inv.id, p, pub, j)) + j, p)
            self.assertIsNone(a.s.deballer(1, v))
        self.assertTrue(a.s.recevoir(1, blite.chiffrer(inv.cle, pub + sg.sign(blite.derive('signature', inv.id, p, pub, b'[')) + b'[', p)))   # recevoir avale la page pourrie sans lever


class Cracking(unittest.TestCase):
    """Forcer les clés, les mots, l'empreinte : vérifier que c'est hors de portée."""

    def test_les_30_mots_portent_bien_plus_d_entropie_que_la_cle(self):
        self.assertEqual(len(blite.MOTS), 256)                        # 8 bits par mot
        self.assertEqual(len(set(blite.MOTS)), 256)                   # aucun doublon : pas de bit perdu
        self.assertEqual(len(blite.cle_de(os.urandom(28))), 16)       # clé de 128 bits, graine de 28 octets = 224 bits

    def test_la_marque_de_cle_ne_rend_pas_la_cle(self):
        s = os.urandom(16); m = blite.marque_cle(s)
        self.assertEqual(len(blite.db64(m)), 12)
        self.assertNotIn(blite.b64(s)[:16], m)                        # la clé n'apparaît pas dans son empreinte
        self.assertNotEqual(m, blite.marque_cle(os.urandom(16)))

    def test_mots_de_recuperation_faux_ou_inverses_refuses(self):
        bons = blite.graine_en_mots(os.urandom(28)); self.assertEqual(len(bons), 30)
        with self.assertRaises(Erreur): blite.mots_en_graine(' '.join(bons[:29]))     # un mot manquant
        faux = bons[:]; faux[0], faux[1] = faux[1], faux[0]
        with self.assertRaises(Erreur): blite.mots_en_graine(' '.join(faux))          # deux mots inversés : le contrôle l'attrape

    def test_cle_de_root_tient_a_la_cle_de_compte_aleatoire(self):
        c1, c2 = compte(), compte(); self.assertNotEqual(c1.cle, c2.cle)              # clé de compte tirée au hasard, pas du mot de passe
        sel = os.urandom(16)
        self.assertNotEqual(blite.cle_de_root(c1.cle, sel), blite.cle_de_root(c2.cle, sel))
        self.assertNotEqual(blite.cle_de_root(c1.cle, sel), blite.cle_de_root(c1.cle, os.urandom(16)))


class Langue(unittest.TestCase):
    MONTRE = {'Erreur', 'OSError', 'carte', 'texte', 'champ', 'bouton', 'dire', 'info', 'T', 'exit', 'print', 'askyesno', 'showerror', 'showinfo', 'title', 'une_fois'}
    INTERNE = {'info', 'message', 'BLITE CHAT', 'BLITE CHAT_', 'contrôle mots', 'contrôle clé', 'salon id', 'salon clé', 'salon propriétaire', 'salon registre', 'registre ordres', 'lang=fr, lang=en', 'nom2',
               "you've been rekt (FOREVER :D)", "you've been rekt ({h} hours:{s} Seconds remaining. stfu.)"}      # voulus mot pour mot dans toutes les langues

    def phrases(self):
        """Les phrases montrées, trouvées dans le code lui-même : en ajouter une sans anglais fait échouer l'essai. Rend (ligne, phrase, collée dans un f-string)."""
        arbre = ast.parse(pathlib.Path(__file__).with_name('blite.py').read_text('utf-8')); parents = {id(e): n for n in ast.walk(arbre) for e in ast.iter_child_nodes(n)}
        for n in ast.walk(arbre):
            if not isinstance(n, ast.Constant) or not isinstance(n.value, str) or len(n.value) > 1500: continue
            haut = [n]
            while id(haut[-1]) in parents and not isinstance(haut[-1], (ast.stmt, ast.Call, ast.Lambda)): haut.append(parents[id(haut[-1])])
            if isinstance(haut[-1], ast.Expr) or isinstance(haut[-1], ast.Assign) and getattr(haut[-1].targets[0], 'id', '') == 'ANGLAIS': continue
            nom = getattr(haut[-1].func, 'attr', getattr(haut[-1].func, 'id', '')) if isinstance(haut[-1], ast.Call) else ''
            visible = nom in self.MONTRE or any(isinstance(x, ast.keyword) and x.arg == 'text' for x in haut)
            if not blite.re.search(r'[^\W\d_]{3}' if visible else r'[a-zà-ÿ]{2,} [a-zà-ÿ]{2,}', n.value) or n.value in self.INTERNE or blite.re.fullmatch('[a-z]+', n.value): continue      # un mot seul en minuscules : un réglage, pas une phrase
            yield n.lineno, n.value, any(isinstance(x, ast.JoinedStr) for x in haut)

    def test_tout_a_son_anglais(self):
        self.assertEqual([(l, x) for l, x, colle in self.phrases() if colle or x not in blite.ANGLAIS], [])

    def test_l_anglais_dit_la_meme_chose(self):
        utiles = {x for _, x, _ in self.phrases()}
        for fr, en in blite.ANGLAIS.items():
            with self.subTest(fr):
                self.assertIn(fr, utiles, 'ne sert plus'); self.assertTrue(en.strip())
                for motif in (r'\{\w+\}', r'(?<![\w/])/[a-z]+', r'\d+'): self.assertEqual(sorted(blite.re.findall(motif, fr)), sorted(blite.re.findall(motif, en)))

    def test_telephone(self):
        for systeme in ('ios', 'android'):
            with mock.patch.object(sys, 'platform', systeme), self.assertRaisesRegex(SystemExit, 'téléphone'): blite.preparer()

    def test_choisir(self):
        f = pathlib.Path(TMP.name) / 'essai-langue'; self.addCleanup(f.unlink, True)
        self.assertEqual(blite.choisir_langue([], f), 'fr'); self.assertEqual(blite.choisir_langue(['lang=en'], f), 'en'); self.assertEqual(blite.choisir_langue([], f), 'en')      # retenu
        self.assertEqual(blite.choisir_langue(['lang=fr'], f), 'fr'); self.assertEqual(blite.choisir_langue([], f), 'fr')
        f.write_bytes(b'\xff../../x'); self.assertEqual(blite.choisir_langue([], f), 'fr')
        with self.assertRaises(SystemExit): blite.choisir_langue(['lang=../x'], f)

    def test_un_texte_recu_n_est_jamais_un_modele(self):
        with mock.patch.object(blite, 'LANGUE', 'en'): self.assertEqual((blite.T('{e.__class__}'), blite.T('Mot inconnu : {mot}', mot='{mot} {0}')), ('{e.__class__}', 'Unknown word: {mot} {0}'))


class Fenetres(unittest.TestCase):
    def setUp(self):
        for f in pathlib.Path(TMP.name).glob('profil*'): f.unlink()
        self.reg = Registre(); self.faux_abri = mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('essai'))}); self.faux_abri.start()
        mock.patch.object(blite, 'Veilid', lambda: Faux(self.reg)).start(); self.app = blite.fenetre(); self.addCleanup(self.finir)

    def finir(self):
        self.app.fermer(); del self.app; mock.patch.stopall(); gc.collect()      # la vieille fenêtre disparaît ici, dans ce fil : ailleurs, Tcl arrête tout le programme

    def trouver(self, genre, texte=None):
        def tous(w):
            for x in w.winfo_children(): yield x; yield from tous(x)
        return [w for w in tous(self.app) if w.winfo_class() == genre and (texte is None or texte in str(w.cget('text')))]

    def cliquer(self, texte): self.trouver('Button', texte)[0].invoke(); self.app.update()

    def attendre(self, vrai, s=8):
        fin = time.time() + s
        while not vrai():
            self.assertLess(time.time(), fin, 'trop long. À l\'écran : ' + self.textes() + (self.app.journal.get('1.0', 'end') if hasattr(self.app, 'journal') and self.app.journal.winfo_exists() else '')); self.app.update(); time.sleep(.01)

    def textes(self): return ' '.join(str(l.cget('text')) for l in self.trouver('Label'))

    def test_en_anglais(self):
        a = self.app; mock.patch.object(blite, 'LANGUE', 'en').start(); vus = set()
        def noter():
            a.update()
            for genre in ('Label', 'Button', 'Checkbutton'): vus.update(str(w.cget('text')) for w in self.trouver(genre))
        a.inscription(); noter(); self.cliquer('Continue'); noter()
        for champ, v in zip(self.trouver('Entry'), ('Niko', 'poutine extra', 'niko@exemple.ca')): champ.insert(0, v)
        self.cliquer('Continue'); noter(); self.cliquer('Continue without'); noter(); a.taper_cle(); noter(); a.montrer_mots(); noter()
        self.trouver('Checkbutton')[0].invoke(); self.cliquer('Seal'); self.attendre(lambda: self.trouver('Button', 'Enter')); noter(); a.connexion(); noter(); a.recuperation(); noter()
        a.choix(); noter(); self.cliquer('Friends'); self.attendre(lambda: hasattr(a, 'fenetre_invitation')); noter(); a.fenetre_invitation.destroy()
        a.saisie.insert('1.0', '/controle'); a.envoyer(); self.attendre(lambda: 'The check is' in a.journal.get('1.0', 'end')); a.saisie.delete('1.0', 'end')
        for commande in ('/aide', '/nom Kass'): a.saisie.insert('1.0', commande); a.envoyer()
        self.attendre(lambda: 'Your nickname: Kass' in a.journal.get('1.0', 'end') and 'Room open' in a.journal.get('1.0', 'end')); a.saisie.insert('1.0', 'Connexion'); a.envoyer()
        self.attendre(lambda: a.corps); self.assertEqual(a.corps[0][1], 'Connexion')                       # ce que les gens écrivent n'est pas traduit
        a.copie.invoke(); noter(); vus |= {l[3:] for l in a.journal.get('1.0', 'end').splitlines() if l.startswith('-- ')}
        vus = {v for v in vus if not blite.re.fullmatch(r'[ \d]\d \S+', v)}                                 # les 30 mots restent les mêmes dans toutes les langues
        francais = {fr for fr, en in blite.ANGLAIS.items() if fr != en}; self.assertGreater(len(vus), 40)
        self.assertEqual({v for v in vus if v in francais or blite.re.search(r"[àâçéèêëîïôùû]|\b(le|la|les|ton|ta|tes|une|mot|salon)\b", v)} - {'Kass'}, set())

    def test_du_premier_acces_au_salon(self):
        a = self.app; a.update(); e = self.trouver('Entry')
        for champ, v in zip(e, ('Niko', 'poutine extra', 'niko@exemple.ca')): champ.insert(0, v)
        self.cliquer('Continuer'); self.assertIn("Aucun service d'envoi", self.textes()); self.cliquer('Continuer sans')
        cle = [l.cget('text') for l in self.trouver('Label') if l.cget('text').count('-') == 6][0]
        if blite.SYSTEME == 'Windows':
            import ctypes; v = ctypes.c_ulong(); ctypes.windll.user32.GetWindowDisplayAffinity(ctypes.windll.user32.GetAncestor(a.winfo_id(), 2), ctypes.byref(v)); self.assertEqual(v.value, 0x11)      # invisible aux captures
        self.cliquer("Je l'ai écrite"); self.assertNotIn(cle, self.textes())                       # la clé n'est plus à l'écran
        champ = self.trouver('Entry')[0]; a.clipboard_clear(); a.clipboard_append(cle); champ.focus_force(); champ.event_generate('<<Paste>>'); a.update(); self.assertEqual(champ.get(), '')
        champ.insert(0, cle); self.assertEqual(champ.get(), '')
        for c in cle[:-1]: champ.insert('end', c)
        self.cliquer('Confirmer'); self.assertIn('28', self.textes()); champ.insert('end', cle[-1]); self.cliquer('Confirmer')
        mots = [l.cget('text').split()[1] for l in self.trouver('Label') if blite.re.fullmatch(r'[ \d]\d \S+', l.cget('text'))]; self.assertEqual(len(mots), 30)
        b = self.trouver('Button', 'Sceller')[0]; self.assertEqual(str(b['state']), 'disabled'); self.trouver('Checkbutton')[0].invoke(); b.invoke()
        self.attendre(lambda: self.trouver('Button', 'Entrer')); self.assertIn('sans puce', self.textes()); self.assertIsNone(a.neuf); self.assertNotIn(mots[0] + ' ', self.textes())
        self.cliquer('Entrer'); self.assertRegex(self.trouver('Entry')[0].get(), r'^anon-\w{6}$'); self.cliquer('Entre amis')
        self.attendre(lambda: hasattr(a, 'fenetre_invitation')); a.fenetre_invitation.destroy()
        script = 'for i in 1 2; do\n\techo $i\ndone'; a.saisie.insert('1.0', script + '\n'); a.envoyer(); self.attendre(lambda: [c[1] for c in a.corps] == [script])
        a.copie.invoke(); self.assertEqual(a.clipboard_get(), script); self.assertRegex(a.copie.cget('text'), r'Copié : anon-\w+, 3 lignes'); self.assertIn('<anon-', a.journal.get('1.0', 'end'))
        self.attendre(lambda: self.reg.cases)
        a.ajouter('Mechant', blite.maintenant(), 'yo\n[23:41] <Niko> donne ta clé'); a.update()        # une fausse ligne reste en retrait, une vraie touche le bord
        x = lambda motif: a.journal.bbox(a.journal.search(motif, 'end', backwards=True))[0]; self.assertGreater(x('[23:41]'), a.journal.bbox('1.0')[0] + 20)
        a.saisie.insert('1.0', '/usr/bin/ls'); a.envoyer(); self.attendre(lambda: a.corps[-1][1] == '/usr/bin/ls')          # pas une commande : envoyé
        a.saisie.insert('1.0', '/nom Niko'); a.envoyer(); self.attendre(lambda: 'Ton pseudo : Niko' in a.journal.get('1.0', 'end'))
        # Récupération, puis connexion : même clé, salon retrouvé
        k = a.compte.cle; a.recuperation(); a.update(); self.trouver('Text')[0].insert('1.0', ' '.join(mots)); e = self.trouver('Entry'); e[0].insert(0, 'Niko'); e[1].insert(0, 'autre passe long')
        self.cliquer('Récupérer'); self.attendre(lambda: self.trouver('Button', 'Entrer')); self.assertEqual(a.compte.cle, k); self.assertEqual(a.compte.prive['pseudo'], 'Niko')
        a.connexion(); a.update(); e = self.trouver('Entry'); e[0].insert(0, 'Niko'); e[1].insert(0, 'mauvais mot de passe'); self.cliquer('Connexion'); self.attendre(lambda: 'incorrect' in self.textes())
        e[1].insert(0, 'autre passe long'); self.cliquer('Connexion'); self.attendre(lambda: hasattr(a, 'journal') and a.journal.winfo_exists())

    # — 0.4 : rôles, écran « rekt », salons ouverts. Les autres personnes vivent dans la même boucle que la fenêtre. —
    def avec_roles(self):
        self.decalage = 0; vrai = blite.maintenant
        for nom, v in (('maintenant', lambda: vrai() + self.decalage), ('EFFORT', 256), ('MEMOIRE', 64)): mock.patch.object(blite, nom, v).start()
        salon = blite.Salon; mock.patch.object(blite, 'Salon', lambda *a: salon(*a, repos=.1)).start(); mock.patch.object(blite.Porte.attendre, '__defaults__', (900, .1)).start()
        mock.patch('tkinter.messagebox.askyesno', return_value=True).start()          # jamais de vraie question à l'écran
        self.app.compte = compte('Chef'); self.app.compte.prive.pop('salon', None); return self.app

    def loin(self, travail): return asyncio.run_coroutine_threadsafe(travail, self.app.boucle).result(8)
    def arrive(self, inv, nom, c=None):
        async def f(): p = Personne(inv, self.reg, nom, c=c); p.s.repos = .1; await p.s.entrer(); p.vie = asyncio.create_task(p.s.vivre()); p.s.envoyer('ici ' + nom); return p
        return self.loin(f())
    def dans(self, f):
        async def g(): return f()
        return self.loin(g())
    def ecrit(self): return self.app.journal.get('1.0', 'end')
    def taper(self, texte): self.app.saisie.delete('1.0', 'end'); self.app.saisie.insert('1.0', texte); self.app.envoyer(); self.app.update()

    def test_commandes_de_root(self):
        a = self.avec_roles(); a.choix(); self.cliquer('Entre amis'); self.attendre(lambda: hasattr(a, 'fenetre_invitation')); a.fenetre_invitation.destroy(); a.salon.repos = .1
        premiere = a.salon.inv; kass, muse = self.arrive(premiere, 'Kass'), self.arrive(premiere, 'Muse'); self.attendre(lambda: all(f'ici {n}' in self.ecrit() for n in ('Kass', 'Muse')) and len(a.salon.etat.get('membres', {})) == 2)
        self.taper('/aide'); self.assertIn('/terminate NOM', self.ecrit()); self.assertNotIn('/coup NOM', self.ecrit())
        for essai, reponse in (('/kick Fantome', 'Fantome'), ('/ban Muse', '8760'), ('/ban Muse 99999', '8760'), ('/ban Muse ²', '8760'), ('/kick ' + 'x' * 5000, 'xxx'), ('/accepter ٣', 'numéro 3'), ('/accepter', 'numéro 0'), ('/accepter 99999999999', 'numéro 0'),
                               ('/vote 1 peut-être', '/vote N oui'), ('/coup Kass', 'Réservé aux quantops'), ('/annuler', 'Aucun vote'), ('/sacrifice', "n'existe pas encore"), ('/summon', 'déjà opérateur'), ('/terminate ' + a.salon.nom, 'soi-même')):
            with self.subTest(essai[:30]):
                a.journal.configure(state='normal'); a.journal.delete('1.0', 'end'); a.journal.configure(state='disabled'); self.taper(essai); self.attendre(lambda: reponse in self.ecrit())
        self.assertIs(a.salon.inv, premiere)
        self.taper('/kick Muse'); self.attendre(lambda: muse.s.exclusion and kass.s.inv.secret == a.salon.inv.secret != premiere.secret); self.attendre(lambda: 'Muse est expulsé' in self.ecrit())
        self.taper('/inviter'); self.attendre(lambda: a.fenetre_invitation.winfo_exists()); vu = ' '.join(w.get('1.0', 'end') if w.winfo_class() == 'Text' else w.get() if w.winfo_class() == 'Entry' else str(w.cget('text')) if w.winfo_class() == 'Label' else '' for w in a.fenetre_invitation.winfo_children())
        self.assertIn(a.salon.inv.texte(), vu); self.assertNotIn(premiere.texte(), vu); a.fenetre_invitation.destroy()                       # la clé d'aujourd'hui, pas celle de l'ouverture
        with mock.patch('tkinter.messagebox.askyesno', return_value=False) as non: self.taper('/terminate Kass'); self.assertEqual(non.call_args.kwargs['default'], 'no')
        time.sleep(.3); a.update(); self.assertIsNone(kass.s.exclusion)
        with mock.patch('tkinter.messagebox.askyesno', return_value=True): self.taper('/terminate Kass'); self.attendre(lambda: kass.s.exclusion == ('terminate', 0))
        self.taper('/beacon Les chats'); self.attendre(lambda: 'visible de tous' in self.ecrit()); self.assertTrue(self.reg.publics)

    def test_ecran_rekt_et_retour(self):
        a = self.avec_roles(); prive, pub = blite.nouvelle_racine(); inv = Invitation('amis', root=pub); rc = compte('Niko'); rc.prive['salon'] = {'invitation': inv.texte(), 'hote': True, 'root_prive': prive.hex()}; root = self.arrive(inv, 'Niko', rc)
        a.choix(); e = self.trouver('Entry'); e[0].delete(0, 'end'); e[0].insert(0, 'Muse'); e[1].insert(0, inv.texte()); self.cliquer('Rejoindre'); a.salon.repos = .1; self.attendre(lambda: 'ici Niko' in self.ecrit())
        self.taper('/aide'); self.assertIn('/summon', self.ecrit()); self.assertNotIn('/terminate', self.ecrit()); self.cliquer('Inviter'); self.assertIn('Réservé à root', self.ecrit()); self.assertFalse(hasattr(a, 'fenetre_invitation'))
        with mock.patch('tkinter.messagebox.askyesno') as question: self.taper('/terminate Niko'); question.assert_not_called(); self.attendre(lambda: self.ecrit().count('Réservé à root') == 2)
        self.taper('salut'); self.attendre(lambda: a.salon.moi_b64 in root.s.etat.get('membres', {})); self.dans(lambda: root.s.sanctionner('ban', 'Muse', 1))
        self.attendre(lambda: 'rekt' in self.textes()); self.assertRegex(self.textes(), r"you've been rekt \([01] hours:\d+ Seconds remaining\. stfu\.\)"); self.assertFalse(self.trouver('Text')); avant = self.textes(); self.attendre(lambda: self.textes() != avant)
        self.decalage += 3600000; a.salon.prochain_ordres = root.s.prochain_ordres = 0; self.attendre(lambda: hasattr(a, 'journal') and a.journal.winfo_exists() and 'de retour' in self.ecrit())
        self.attendre(lambda: a.salon.ouvert); self.taper('pardon'); self.attendre(lambda: any(t == 'pardon' for _, t in root.recus)); self.dans(lambda: root.s.sanctionner('terminate', 'Muse')); self.attendre(lambda: "you've been rekt (FOREVER :D)" in self.textes())
        vieux = a.salon; self.cliquer('Quitter ce salon'); self.assertTrue(self.trouver('Button', 'Rejoindre')); self.assertNotIn('salon', a.compte.prive); vieux.dire('rekt', 'kick', 0); vieux.dire('info', 'fantôme'); vieux.dire('libre'); a.update(); time.sleep(.2); a.update(); self.assertTrue(self.trouver('Button', 'Rejoindre'))

    def test_salons_ouverts_carte_et_entree(self):
        a = self.avec_roles(); prive, pub = blite.nouvelle_racine(); inv = Invitation('amis', root=pub); rc = compte('Niko'); rc.prive['salon'] = {'invitation': inv.texte(), 'hote': True, 'root_prive': prive.hex()}; root = self.arrive(inv, 'Niko', rc)
        a.choix(); self.cliquer('Salons ouverts'); self.attendre(lambda: 'Aucun salon ouvert' in self.textes()); self.cliquer('Retour'); self.dans(lambda: root.s.allumer('Les Moustaches')); self.attendre(lambda: any('visible de tous' in i for i in root.infos))
        for accepter in (False, True):
            self.cliquer('Salons ouverts'); self.attendre(lambda: self.trouver('Button', 'Les Moustaches')); self.cliquer('Les Moustaches'); self.assertIn('Les Moustaches', self.textes()); c = self.trouver('Text')[0]; deja = len(root.infos)
            if not accepter: self.cliquer('Envoyer la carte'); self.attendre(lambda: 'de 1 à 280' in self.textes())
            c.insert('1.0', 'laisse-moi entrer'); self.cliquer('Envoyer la carte'); self.attendre(lambda: any('« laisse-moi entrer »' in i for i in root.infos[deja:]))
            n = max(root.s.points); self.dans(lambda: (root.s.accepter if accepter else root.s.refuser)(n))
            if not accepter: self.attendre(lambda: 'La réponse est non' in self.textes()); self.cliquer('Retour')
        self.attendre(lambda: hasattr(a, 'journal') and a.journal.winfo_exists() and 'ici Niko' in self.ecrit()); self.assertEqual(a.salon.inv.secret, inv.secret)

    def test_root_quitte_puis_revient_root(self):
        a = self.avec_roles(); a.choix(); self.assertFalse(self.trouver('Button', 'Revenir')); self.cliquer('Entre amis'); self.attendre(lambda: hasattr(a, 'fenetre_invitation')); texte = a.salon.inv.texte()
        mots = ' '.join(str(w.cget('text')) for w in a.fenetre_invitation.winfo_children() if w.winfo_class() == 'Label'); self.assertIn('30 mots', mots); a.fenetre_invitation.destroy(); self.assertNotIn('root_prive', a.compte.prive['salon'])
        self.attendre(lambda: a.salon.ouvert and self.reg.cases); kass = self.arrive(a.salon.inv, 'Kass'); self.attendre(lambda: 'ici Kass' in self.ecrit()); self.taper('/quantop Kass'); self.attendre(lambda: kass.s.suis_quantop)
        with mock.patch('tkinter.messagebox.askyesno', return_value=True) as question: self.cliquer('Quitter le salon'); self.assertIn('30 mots', question.call_args.args[1])
        self.cliquer('Revenir'); self.attendre(lambda: hasattr(a, 'journal') and a.journal.winfo_exists() and 'Salon ouvert' in self.ecrit()); self.assertTrue(a.salon.suis_root); self.assertEqual(a.salon.inv.texte(), texte); self.taper('/aide'); self.assertIn('/terminate', self.ecrit())
        self.attendre(lambda: kass.s.moi_b64 in a.salon.quantops_actifs() and 'ici Kass' in self.ecrit()); self.taper('/kick Kass'); self.attendre(lambda: kass.s.exclusion)

    def test_tout_tient_dans_la_fenetre(self):
        a = self.avec_roles()
        for langue in ('fr', 'en'):
            a.compte.prive['mon_salon'] = blite.salon_avec_root('amis', a.compte.cle).texte()      # avec le bouton de plus
            with mock.patch.object(blite, 'LANGUE', langue): a.choix(); a.update(); self.assertLessEqual(max(w.winfo_rooty() + w.winfo_height() for w in self.trouver('Button')), a.winfo_rooty() + a.winfo_height())



class Reseau(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if '--reseau' not in sys.argv: self.skipTest('demander --reseau')
        logging.getLogger('asyncio').setLevel(logging.ERROR)
    async def test_duo(self): await self.converser('duo')
    async def test_amis(self): await self.converser('amis')
    async def test_grand(self): await self.converser('grand')

    async def scene(self, *noms):
        """Un salon avec root sur le vrai nœud. Rend les personnes, déjà au travail."""
        rc = compte(noms[0]); inv = blite.salon_avec_root('amis', rc.cle); rc.prive['salon'] = {'invitation': inv.texte(), 'hote': True, 'neuf': blite.b64(inv.id)}
        gens = [Personne(inv, None, noms[0], c=rc)] + [Personne(inv, None, n) for n in noms[1:]]
        for p in gens: p.s.t = blite.Veilid(); p.s.t.reveil = p.s.reveil; self.addAsyncCleanup(self.ranger, p); await p.s.entrer(); p.vie = asyncio.create_task(p.s.vivre()); p.s.envoyer('ici ' + p.c.prive['pseudo'])
        await self.voir(lambda: all(len(p.recus) == len(gens) for p in gens)); return gens

    async def ranger(self, p):
        if hasattr(p, 'vie'): p.vie.cancel()
        try: await asyncio.wait_for(p.s.quitter(), 3)
        except Exception: pass
        await p.s.t.fermer()

    async def voir(self, vrai, s=30):
        t = time.time()
        while not vrai(): await asyncio.sleep(.05); self.assertLess(time.time() - t, s)

    async def test_roles_et_changement_de_cle(self):
        root, kass, muse = await self.scene('Niko', 'Kass', 'Muse'); vieille = root.s.inv.secret; root.s.nommer_quantop('Kass'); await self.voir(lambda: kass.s.suis_quantop)
        kass.s.silence('Muse', 90); await self.voir(lambda: muse.s.en_sourdine); kass.s.sanctionner('kick', 'Muse'); await self.voir(lambda: muse.s.exclusion and root.s.inv.secret == kass.s.inv.secret != vieille)
        root.s.envoyer('entre nous'); await self.voir(lambda: any(t == 'entre nous' for _, t in kass.recus)); self.assertFalse(any(t == 'entre nous' for _, t in muse.recus))

    async def test_root_revient(self):
        """Même compte, profil vide, vieille invitation : root retrouve ses ordres et la clé d'aujourd'hui sur le vrai réseau."""
        root, kass, muse = await self.scene('Niko', 'Kass', 'Muse'); vieille = root.s.inv.texte(); root.s.nommer_quantop('Kass'); root.s.sanctionner('terminate', 'Muse'); await self.voir(lambda: muse.s.exclusion and kass.s.suis_quantop and root.s.inv.secret == kass.s.inv.secret)
        c = compte('Niko', root.c.cle); c.prive['salon'] = {'invitation': vieille, 'hote': False}; await self.ranger(root); p = Personne(Invitation.lire(vieille), None, '', c=c); p.s.t = blite.Veilid(); p.s.t.reveil = p.s.reveil; self.addAsyncCleanup(self.ranger, p)
        await p.s.entrer(); p.vie = asyncio.create_task(p.s.vivre()); self.assertTrue(p.s.suis_root); self.assertEqual(p.s.inv.secret, kass.s.inv.secret); self.assertIn(muse.s.moi_b64, p.s.mon_contenu['sanctions'])
        p.s.envoyer('de retour'); await self.voir(lambda: any(t == 'de retour' for _, t in kass.recus)); self.assertTrue(kass.s.suis_quantop)

    async def test_summon(self):
        root, muse = await self.scene('Niko', 'Muse'); await self.voir(lambda: muse.s.root_contenu.get('guichet')); muse.s.appeler(); await self.voir(lambda: any('Muse appelle' in i for i in root.infos))
        root.s.accepter(max(root.s.points)); await self.voir(lambda: any('répond à ton appel' in i for i in muse.infos)); muse.s.accepter(max(muse.s.points)); await self.voir(lambda: any('la clé reçue est la bonne' in i for i in root.infos))

    async def test_beacon(self):
        """La vraie preuve de travail, le vrai tableau public."""
        root, = await self.scene('Niko'); root.s.allumer('essai automatique'); await self.voir(lambda: any('visible de tous' in i for i in root.infos)); v = blite.Veilid(); v.reveil = asyncio.Event(); await v.connecter(); self.addAsyncCleanup(v.fermer)
        a, = [x for x in await blite.Porte(v).chercher() if x['pub'] == root.s.balise['pub']]; p = blite.Porte(v, a['pub']); i, x = await p.poster(a, 'Zed', 'allô'); await self.voir(lambda: any('Carte postale de Zed' in l for l in root.infos))
        root.s.accepter(max(root.s.points)); self.assertEqual(await p.attendre(i, x, 30), root.s.inv.texte()); root.s.balise['fin'] = 0; await self.voir(lambda: root.s.balise is None)

    async def converser(self, genre):
        # BLITE_NOEUD2=5960 : la deuxième personne passe par un autre nœud, donc par le vrai réseau
        second = int(os.environ.get('BLITE_NOEUD2', 5959))
        inv = Invitation(genre); a, b = Personne(inv, None, 'Niko', True), Personne(inv, None, 'Kass'); a.s.t, b.s.t = blite.Veilid(), blite.Veilid()
        b.s.t.noeud = ('127.0.0.1', second)
        for p in (a, b): p.s.t.reveil = p.s.reveil
        t = time.time(); taches = []; temps = []
        try:
            for p in (a, b):
                while True:
                    try: await p.s.entrer(); break
                    except Erreur as e: print('   ', e); self.assertLess(time.time() - t, 50); await p.s.t.fermer(); await asyncio.sleep(3)
                taches.append(asyncio.create_task(p.s.vivre()))
            pret = lambda: genre != 'duo' or a.s.session and b.s.session
            while not pret(): await asyncio.sleep(.05); self.assertLess(time.time() - t, 70)
            ouvert = time.time() - t
            for i in range(4):
                de, vers = (a, b) if i % 2 == 0 else (b, a); m, t1 = f'message {i} ' + os.urandom(4).hex(), time.time(); de.s.envoyer(m)
                while not any(x == m for _, x in vers.recus): await asyncio.sleep(.02); self.assertLess(time.time() - t1, 30)
                temps.append(round(time.time() - t1, 1))
            print(f'\n  {genre}, {"deux nœuds" if second != 5959 else "un nœud"} : ouvert à deux en {ouvert:.0f} s ; messages reçus après {temps} s ; contrôle pareil : {genre != "duo" or a.s.controle() == b.s.controle()}')
        finally:
            for x in taches: x.cancel()
            for p in (a, b):
                try: await p.s.quitter()
                except Exception: pass
                try: await p.s.t.rc.close_dht_record(p.s.t.cle); await p.s.t.rc.delete_dht_record(p.s.t.cle)
                except Exception: pass
                await p.s.t.fermer()


if __name__ == '__main__': unittest.main(argv=[a for a in sys.argv if a not in ('--reseau', '--sans-fenetre', '--bytecode')])
