import json
from pathlib import Path
import struct
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import progress


def glb(doc=None, binary=None):
    doc = doc if doc is not None else {'asset': {'version': '2.0'}, 'scenes': [{'nodes': []}], 'scene': 0}
    body = json.dumps(doc, separators=(',', ':')).encode()
    body += b' ' * (-len(body) % 4)
    chunks = struct.pack('<II', len(body), 0x4E4F534A) + body
    if binary is not None:
        binary += b'\x00' * (-len(binary) % 4)
        chunks += struct.pack('<II', len(binary), 0x004E4942) + binary
    return struct.pack('<4sII', b'glTF', 2, len(chunks) + 12) + chunks


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = progress.ProgressStore(Path(self.temp.name) / 'progress')
        self.created = self.store.create()
        self.project = self.store.authenticate(self.created['upload_token'])
        self.raw = glb({'asset': {'version': '2.0'}, 'meshes': [{}], 'animations': [{'name': 'Idle'}, {}]})

    def tearDown(self):
        self.temp.cleanup()

    def test_publish_manifest_asset_and_credentials(self):
        result = self.store.publish(self.project, self.raw, 'first draft', 'draft-one')
        self.assertFalse(result['duplicate'])
        self.assertEqual(result['animations'], ['Idle', 'Animation 2'])
        self.assertEqual(result['mesh_count'], 1)
        manifest = self.store.manifest(self.created['id'])
        self.assertEqual(manifest['current_revision'], result['id'])
        self.assertEqual(manifest['revisions'][0]['note'], 'first draft')
        self.assertEqual(self.store.asset(self.created['id'], result['id']).read_bytes(), self.raw)
        serialized = json.dumps(manifest)
        for forbidden in [self.created['upload_token'], self.project['_token_hash'], str(self.store.root)]:
            self.assertNotIn(forbidden, serialized)
        self.assertNotIn(self.created['upload_token'].encode(), self.store.path.read_bytes())
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.store.root.stat().st_mode & 0o777, 0o700)

    def test_authentication_and_cross_project_credentials(self):
        self.assertIsNone(self.store.authenticate('wrong-token'))
        other = self.store.create()
        other_project = self.store.authenticate(other['upload_token'])
        forged = dict(other_project, id=self.project['id'])
        with self.assertRaises(progress.ProgressInvalid):
            self.store.publish(forged, self.raw)
        item = self.store.publish(self.project, self.raw)
        self.assertIsNone(self.store.asset(other['id'], item['id']))
        self.assertIsNone(self.store.manifest('../progress.sqlite'))
        self.assertIsNone(self.store.asset(self.project['id'], '../../etc/passwd'))

    def test_idempotent_content_and_client_ids(self):
        one = self.store.publish(self.project, self.raw, 'first', 'same-id')
        duplicate = self.store.publish(self.project, self.raw, 'ignored changed note', 'same-id')
        self.assertEqual(one['id'], duplicate['id'])
        self.assertTrue(duplicate['duplicate'])
        self.assertEqual(len(self.store.manifest(self.project['id'])['revisions']), 1)
        with self.assertRaises(progress.ProgressInvalid):
            self.store.publish(self.project, glb(), client_id='same-id')
        two = self.store.publish(self.project, self.raw, client_id='another-id')
        self.assertNotEqual(one['id'], two['id'])
        self.assertEqual(self.store.manifest(self.project['id'])['current_revision'], two['id'])

    def test_expired_token_cannot_publish_but_viewer_remains(self):
        item = self.store.publish(self.project, self.raw)
        with self.store.db() as db:
            db.execute('UPDATE projects SET expires_at=? WHERE id=?', (time.time() - 1, self.project['id']))
        self.assertEqual(self.store.authenticate(self.created['upload_token'])['status'], 'expired')
        with self.assertRaises(progress.ProgressExpired):
            self.store.publish(self.project, self.raw, client_id='late')
        self.assertEqual(self.store.manifest(self.project['id'])['current_revision'], item['id'])
        self.assertIsNotNone(self.store.asset(self.project['id'], item['id']))

    def test_malformed_glb_is_rejected(self):
        for data in [b'', b'not a model at all here', self.raw[:-1], b'bad!' + self.raw[4:],
                     self.raw[:4] + struct.pack('<I', 1) + self.raw[8:], glb({'asset': {'version': '1.0'}}),
                     glb({'asset': {'version': '2.0'}, 'animations': 'not-array'})]:
            with self.subTest(data=data[:16]):
                with self.assertRaises(progress.ProgressInvalid):
                    self.store.publish(self.project, data)
        self.assertEqual(self.store.manifest(self.project['id'])['revisions'], [])

    def test_external_uri_rejection_in_core_and_extensions(self):
        for uri in ['https://example.com/a.png', '//example.com/a.png', 'file:///etc/passwd', 'image.png', '../other.bin']:
            for key in ['images', 'buffers']:
                doc = {'asset': {'version': '2.0'}, key: [{'uri': uri, 'byteLength': 4}]}
                with self.subTest(uri=uri, key=key):
                    with self.assertRaises(progress.ProgressInvalid):
                        progress.inspect_glb(glb(doc))
        doc = {'asset': {'version': '2.0'}, 'extensions': {'CUSTOM': {'uri': 'https://example.com'}}}
        with self.assertRaises(progress.ProgressInvalid):
            progress.inspect_glb(glb(doc))
        self.assertEqual(progress.inspect_glb(glb({'asset': {'version': '2.0'}, 'images': [{'uri': 'data:image/png;base64,aGVsbG8='}]}))['mesh_count'], 0)

    def test_embedded_bin_validation_and_compression_metadata(self):
        doc = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': 4}], 'extensionsUsed': ['KHR_draco_mesh_compression'],
               'meshes': [{'primitives': [{'extensions': {'KHR_draco_mesh_compression': {'bufferView': 0}}}]}]}
        self.assertEqual(progress.inspect_glb(glb(doc, b'abcd'))['mesh_count'], 1)
        with self.assertRaises(progress.ProgressInvalid):
            progress.inspect_glb(glb(doc))

    def test_quotas_and_note_validation(self):
        with patch.object(progress, 'MAX_UPLOAD_BYTES', len(self.raw) - 1):
            with self.assertRaises(progress.ProgressQuota):
                self.store.publish(self.project, self.raw)
        with patch.object(progress, 'MAX_PROJECT_BYTES', len(self.raw) - 1):
            with self.assertRaises(progress.ProgressQuota):
                self.store.publish(self.project, self.raw)
        one = self.store.publish(self.project, self.raw)
        with patch.object(progress, 'MAX_REVISIONS', 1):
            with self.assertRaises(progress.ProgressQuota):
                self.store.publish(self.project, glb(), client_id='second')
            self.assertTrue(self.store.publish(self.project, self.raw)['duplicate'])
        with self.assertRaises(progress.ProgressInvalid):
            self.store.publish(self.project, self.raw, note='x' * 4001)
        self.assertEqual(self.store.manifest(self.project['id'])['current_revision'], one['id'])

    def test_atomic_failed_write_preserves_current_and_cleans_temp(self):
        one = self.store.publish(self.project, self.raw)
        original_link = progress.os.link
        def fail_after_complete_file(src, dest):
            self.assertEqual(Path(src).read_bytes(), glb())
            self.assertEqual(self.store.manifest(self.project['id'])['current_revision'], one['id'])
            raise OSError('simulated publication failure')
        with patch.object(progress.os, 'link', side_effect=fail_after_complete_file):
            with self.assertRaises(OSError):
                self.store.publish(self.project, glb(), client_id='failed')
        files = list((self.store.files / self.project['id']).iterdir())
        self.assertEqual([p.name for p in files], [one['id'] + '.glb'])
        self.assertEqual(self.store.manifest(self.project['id'])['current_revision'], one['id'])

    def test_revision_collision_does_not_overwrite_or_delete(self):
        one = self.store.publish(self.project, self.raw)
        with patch.object(progress.uuid, 'uuid4', return_value=SimpleNamespace(hex=one['id'])):
            with self.assertRaises(FileExistsError):
                self.store.publish(self.project, glb(), client_id='collision')
        self.assertEqual(self.store.asset(self.project['id'], one['id']).read_bytes(), self.raw)

if __name__ == '__main__':
    unittest.main()
