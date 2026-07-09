import unittest
from unittest.mock import patch, MagicMock
from backend.app.services import similarity_search

class TestSimilaritySearch(unittest.TestCase):

    @patch('backend.app.services.similarity_search.embedding_service')
    @patch('backend.app.services.similarity_search.supabase_client')
    def test_vector_search_filters(self, mock_supabase, mock_embedding):
        """
        Verify that all filters (owner_type, user_id, document_id)
        are correctly passed to the match_chunks RPC.
        """
        # Setup mocks
        fake_vector = [0.1] * 384
        mock_embedding.embed_query.return_value = fake_vector

        mock_rpc_response = [
            {"chunk_text": "Test chunk", "metadata": {}, "similarity": 0.9}
        ]
        mock_supabase.rpc.return_value = mock_rpc_response

        # Test parameters
        params = {
            "text": "search query",
            "owner_type": "user",
            "user_id": "uid_123",
            "document_id": "doc_456"
        }

        result = similarity_search.vector_search(**params)

        # Verify RPC call
        mock_supabase.rpc.assert_called_once_with(
            "match_chunks",
            {
                "query_embedding": fake_vector,
                "match_count": 8,
                "filter_owner_type": "user",
                "filter_user_id": "uid_123",
                "filter_document_id": "doc_456"
            }
        )
        self.assertEqual(result, mock_rpc_response)

    @patch('backend.app.services.similarity_search.embedding_service')
    @patch('backend.app.services.similarity_search.supabase_client')
    def test_vector_search_minimal_params(self, mock_supabase, mock_embedding):
        """Verify search works with only text (all filters None)."""
        fake_vector = [0.1] * 384
        mock_embedding.embed_query.return_value = fake_vector
        mock_supabase.rpc.return_value = []

        similarity_search.vector_search("just text")

        mock_supabase.rpc.assert_called_once_with(
            "match_chunks",
            {
                "query_embedding": fake_vector,
                "match_count": 8,
                "filter_owner_type": None,
                "filter_user_id": None,
                "filter_document_id": None
            }
        )

if __name__ == "__main__":
    unittest.main()
