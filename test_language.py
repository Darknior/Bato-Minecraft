from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import menu


class Language(unittest.TestCase):
    def test_auto(self):
        with TemporaryDirectory() as d:
            config = Path(d) / 'batocera.conf'
            settings = Path(d) / 'es_settings.cfg'
            self.assertEqual(menu.es_language(config, settings), 'en')
            settings.write_text('<config><string name="Language" value="fr_FR"/></config>')
            self.assertEqual(menu.es_language(config, settings), 'fr')
            for code in ('fr', 'fr_CA', 'fr-FR', 'FR_BE.UTF-8', 'en_US', 'es_ES', 'french'):
                config.write_text('#system.language=fr_FR\nsystem.language=' + code)
                self.assertEqual(menu.es_language(config, settings), 'fr' if code in
                                 ('fr', 'fr_CA', 'fr-FR', 'FR_BE.UTF-8') else 'en')

    def test_preference(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(menu.preference(root), 'auto')
            for value in ('auto', 'fr', 'en', 'invalid'):
                (root / 'language.txt').write_text(value + '\n')
                self.assertEqual(menu.preference(root), 'auto' if value == 'invalid' else value)

    def test_dynamic_messages(self):
        for fr, en in [
            ('1 mise à jour compatible · 2 conflits', '1 compatible update · 2 conflicts'),
            ('2 mises à jour compatibles · bilan partiel', '2 compatible updates · partial results'),
            ('Aucune mise à jour compatible · 1 conflit', 'No compatible updates · 1 conflict'),
            ('26.4 · à vérifier', '26.4 · check required'),
            ('Installation · Ressources Mojang · 17 / 25', 'Installation · Mojang assets · 17 / 25'),
            ('sodium requiert minecraft 26.3.x', 'sodium requires minecraft 26.3.x'),
            ('Profil appliqué  ·  Lumière', 'Preset applied  ·  Lighting'),
            ('Erreur · Empreinte invalide', 'Error · Checksum mismatch'),
            ('Textures d’origine   ·   Sans shaders   ·   Simulation 12 chunks',
             'Original textures   ·   Shaders off   ·   Simulation 12 chunks')
        ]:
            self.assertEqual(menu.translate(fr, 'fr'), fr)
            self.assertEqual(menu.translate(fr, 'en'), en)
