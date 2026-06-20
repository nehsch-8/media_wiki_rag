import unittest
import shutil
from pathlib import Path

# own, local imports
from src.openWebUI_upload_context import get_knowledge_bases, find_or_create_knowledge_base, set_knowledge_base_access
from src.config.config_project import LLM_KNOWLEDGE_BASE_NAME

# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestOpenWebUiUploads(unittest.TestCase):
    """Basic tests for similarity search over wiki embeddings."""

    def test_knowledge_base_creation(self):
        kb_id = find_or_create_knowledge_base("TEST_KB")
        kb_list = get_knowledge_bases()
        self.assertIn(kb_id, [kb["id"] for kb in kb_list], "Knowledge base creation failed")

    def test_knowledge_base_access_change(self):
        kb_id = find_or_create_knowledge_base("TEST_KB")
        self.assertTrue(set_knowledge_base_access(kb_id, "private"), "Knowledge base set to 'private' failed.")
        self.assertTrue(set_knowledge_base_access(kb_id, "public"), "Knowledge base set to 'public' failed.")
        self.assertTrue(set_knowledge_base_access(kb_id, "private"), "Knowledge base set to 'private' failed.")
      

if __name__ == "__main__":
    unittest.main()