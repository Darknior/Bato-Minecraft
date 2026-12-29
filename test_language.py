from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json

import menu


class Language(unittest.TestCase):
    def test_resource_folder(self):
        for name in ('.bato-minecraft', 'Bato Minecraft', 'Bato Minecraft TEST', 'Bato-Minecraft'):
            base = Path('/userdata/roms/ports') / name
            for folder in ('game/resourcepacks/', 'visuals/'):
                self.assertEqual(menu.resource_folder(base, folder), f'roms/ports/{name}/{folder}')
        self.assertEqual(menu.resource_folder(Path('/opt/game'), 'visuals/'), '/opt/game/visuals/')

    def test_auto(self):
        with TemporaryDirectory() as d:
            config = Path(d) / 'batocera.conf'
            settings = Path(d) / 'es_settings.cfg'
            self.assertEqual(menu.es_language(config, settings), 'en')
            settings.write_text('<config><string name="Language" value="fr_FR"/></config>')
            self.assertEqual(menu.es_language(config, settings), 'fr')
            for code, expected in {
                'fr': 'fr', 'fr_CA': 'fr', 'fr-FR': 'fr', 'FR_BE.UTF-8': 'fr', 'en_US': 'en',
                'es_ES': 'es', 'es_MX': 'es', 'pt_BR': 'pt', 'pt_PT': 'pt', 'de_AT': 'de',
                'ja_JP': 'ja', 'zh_CN': 'zh', 'it_IT': 'it', 'ar_EG': 'ar', 'french': 'en',
            }.items():
                config.write_text('#system.language=fr_FR\nsystem.language=' + code)
                self.assertEqual(menu.es_language(config, settings), expected)
        self.assertEqual(menu.resolve_locale('pt-BR.UTF-8', {'pt', 'pt_BR'}), 'pt_BR')

    def test_new_language_and_update(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            raw = json.dumps(dict(name='Example', messages={'Retour':'Original'})).encode()
            menu.load_languages(folder, {'xx': raw, 'yy': raw})
            changed = raw.replace(b'Original', b'Edited')
            (folder/'xx.json').write_bytes(changed)
            (folder/'nl.json').write_text('{"name":"Nederlands","messages":{"Retour":"Terug"}}')
            (folder/'bad.json').write_text('{')
            newer = raw.replace(b'Original', b'Updated')
            names, strings = menu.load_languages(folder, {'xx':newer, 'yy':newer})
            self.assertNotIn('bad', names)
            self.assertEqual(strings['xx']['Retour'], 'Edited')
            self.assertEqual(strings['yy']['Retour'], 'Updated')
            self.assertEqual(strings['nl']['Retour'], 'Terug')
            self.assertEqual(menu.resolve_locale('nl_NL', strings), 'nl')

    def test_bundled_languages(self):
        self.assertTrue(set('en fr es it de pt ar zh ja'.split()) <= set(menu.MESSAGES))
        for code in 'en fr es it de pt ar zh ja'.split():
            messages = menu.MESSAGES[code]
            self.assertEqual(set(messages), set(menu.MESSAGES['en']), code)
            self.assertTrue(all(v.strip() for v in messages.values()))
        self.assertEqual(menu.translate('Lancer Minecraft  26.3', 'ja'), 'Minecraft を起動  26.3')
        self.assertEqual(menu.translate('2 mises à jour compatibles · 2 conflits', 'es'),
                         '2 actualizaciones compatibles · 2 conflictos')
        self.assertEqual(menu.translate('Quitter', 'unknown'), 'Quit')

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

class GameLanguage(unittest.TestCase):
    def test_game_language(self):
        from unittest.mock import patch
        import os
        with TemporaryDirectory() as tmp, patch.dict(os.environ), patch.object(menu, 'es_language', return_value='fr'):
            folder = Path(tmp)
            (folder/'game').mkdir()
            options = folder/'game/options.txt'
            options.write_text('fullscreen:true')
            menu.game_locale(folder)
            self.assertEqual('fr', os.environ['BATO_ES_LANGUAGE'])
            self.assertEqual('fullscreen:true\nlang:fr_fr\n', options.read_text())
            options.write_text('lang:ja_jp\n')
            menu.game_locale(folder)
            self.assertEqual('lang:ja_jp\n', options.read_text())
