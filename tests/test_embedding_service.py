import unittest
from unittest.mock import patch, MagicMock
import numpy as np
from backend.app.services import embedding_service

class TestEmbeddingService(unittest.TestCase):

    @patch('backend.app.services.embedding_service.ollama')
    def test_embed_query_prefix(self, mock_ollama):
        """Test that embed_query prepends the correct prefix."""
        # Mock ollama.embed to return a valid 384-dim vector
        mock_ollama.embed.return_value = {'embedding': [0.1] * 384}

        text = "hello world"
        embedding_service.embed_query(text)

        # Verify that the prefix 'search_query: ' was added
        mock_ollama.embed.assert_called_once_with(
            model=embedding_service.MODEL_NAME,
            input=f"search_query: {text}"
        )

    @patch('backend.app.services.embedding_service.ollama')
    def test_embed_text_prefix(self, mock_ollama):
        """Test that embed_text prepends the correct prefix to chunks."""
        mock_ollama.embed.return_value = {'embedding': [0.1] * 384}

        text = "This is a long text.\n\nThis is another paragraph."
        embedding_service.embed_text(text)

        # Check that at least one call was made with 'search_document: '
        calls = mock_ollama.embed.call_args_list
        for call in calls:
            args, kwargs = call
            self.assertTrue(kwargs['input'].startswith("search_document: "))

    @patch('backend.app.services.embedding_service.ollama')
    def test_vector_length_validation(self, mock_ollama):
        """Test that it raises ValueError if embedding length is not 384."""
        # Return a vector of length 128 instead of 384
        mock_ollama.embed.return_value = {'embedding': [0.1] * 128}

        with self.assertRaises(ValueError) as cm:
            embedding_service.embed_query("test")

        self.assertIn("Unexpected embedding length", str(cm.exception))

    @patch('backend.app.services.embedding_service.ollama')
    def test_l2_normalization(self, mock_ollama):
        """Test that resulting vectors are normalized to length 1.0."""
        # Return a non-normalized vector
        mock_ollama.embed.return_value = {'embedding': [1.0, 2.0] + [0.0] * 382}

        result = embedding_service.embed_query("test")

        # Calculate L2 norm: sqrt(sum(x^2))
        norm = np.linalg.norm(result)
        self.assertAlmostEqual(norm, 1.0, places=5)

    @patch('backend.app.services.embedding_service.ollama')
    @patch('backend.app.services.embedding_service.time.sleep') # Mock sleep to speed up tests
    def test_retry_mechanism(self, mock_sleep, mock_ollama):
        """Test that the service retries up to 3 times on failure."""
        # Mock 2 failures then 1 success
        mock_ollama.embed.side_effect = [
            Exception("API Error 1"),
            Exception("API Error 2"),
            {'embedding': [0.1] * 384}
        ]

        result = embedding_service.embed_query("test")

        self.assertEqual(mock_ollama.embed.call_count, 3)
        self.assertEqual(len(result), 384)

    @patch('backend.app.services.embedding_service.ollama')
    @patch('backend.app.services.embedding_service.time.sleep')
    def test_retry_failure_exhaustion(self, mock_sleep, mock_ollama):
        """Test that it raises the exception after 3 failed attempts."""
        # Mock 3 consecutive failures
        mock_ollama.embed.side_effect = [
            Exception("Fail 1"),
            Exception("Fail 2"),
            Exception("Fail 3")
        ]

        with self.assertRaises(Exception) as cm:
            embedding_service.embed_query("test")

        self.assertEqual(str(cm.exception), "Fail 3")
        self.assertEqual(mock_ollama.embed.call_count, 3)

if __name__ == "__main__":
    unittest.main()
