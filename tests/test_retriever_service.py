import unittest
from unittest.mock import patch, MagicMock
from backend.app.services import retriever_service

class TestRetrieverService(unittest.TestCase):

    @patch('backend.app.services.retriever_service.embedding_service')
    @patch('backend.app.services.retriever_service.similarity_search')
    def test_retrieve_search_basic_flow(self, mock_similarity, mock_embedding):
        """Verify the basic flow from text to retrieved chunks."""
        # Setup mocks
        fake_vector = [0.1] * 384
        mock_embedding.embed_query.return_value = fake_vector

        mock_chunks = [
            {"chunk_text": "Chunk 1", "metadata": {}, "similarity": 0.9},
            {"chunk_text": "Chunk 2", "metadata": {}, "similarity": 0.8},
        ]
        mock_similarity.vector_search.return_value = mock_chunks

        # Execute
        result = retriever_service.retrieve_search("test query")

        # Assertions
        mock_similarity.vector_search.assert_called_once_with(
            text="test query",
            owner_type=None,
            user_id=None,
            document_id=None,
            match_count=8
        )
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["chunk_text"], "Chunk 1")

    @patch('backend.app.services.retriever_service.embedding_service')
    @patch('backend.app.services.retriever_service.similarity_search')
    def test_retrieve_search_deduplication(self, mock_similarity, mock_embedding):
        """Verify that duplicate chunks are removed."""
        mock_embedding.embed_query.return_value = [0.1] * 384

        # Mock results with duplicate content
        mock_chunks = [
            {"chunk_text": "Duplicate text", "metadata": {"id": 1}, "similarity": 0.9},
            {"chunk_text": "Duplicate text", "metadata": {"id": 2}, "similarity": 0.8},
            {"chunk_text": "Unique text", "metadata": {"id": 3}, "similarity": 0.7},
        ]
        mock_similarity.vector_search.return_value = mock_chunks

        result = retriever_service.retrieve_search("test query")

        # Should only have 2 unique chunks
        self.assertEqual(len(result), 2)
        texts = [c["chunk_text"] for c in result]
        self.assertIn("Duplicate text", texts)
        self.assertIn("Unique text", texts)

    @patch('backend.app.services.retriever_service.embedding_service')
    @patch('backend.app.services.retriever_service.similarity_search')
    def test_retrieve_search_context_limit(self, mock_similarity, mock_embedding):
        """Verify that the context length limit (MAX_CONTEXT_CHARS) is respected."""
        mock_embedding.embed_query.return_value = [0.1] * 384

        # Create chunks that will exceed MAX_CONTEXT_CHARS (10,000)
        # 3 chunks of 4,000 chars = 12,000 total
        long_text = "a" * 4000
        mock_chunks = [
            {"chunk_text": long_text, "metadata": {}, "similarity": 0.9},
            {"chunk_text": long_text, "metadata": {}, "similarity": 0.8},
            {"chunk_text": long_text, "metadata": {}, "similarity": 0.7},
        ]
        # We must ensure these are not duplicates for the length limit test to be meaningful
        # Use different text for each
        mock_chunks = [
            {"chunk_text": "A" * 4000, "metadata": {}, "similarity": 0.9},
            {"chunk_text": "B" * 4000, "metadata": {}, "similarity": 0.8},
            {"chunk_text": "C" * 4000, "metadata": {}, "similarity": 0.7},
        ]
        mock_similarity.vector_search.return_value = mock_chunks

        result = retriever_service.retrieve_search("test query")

        # Only 2 chunks should fit (4000 + 4000 = 8000 < 10000; 3rd would make it 12000)
        self.assertEqual(len(result), 2)

if __name__ == "__main__":
    unittest.main()
