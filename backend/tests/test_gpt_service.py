"""
Unit tests for GPT Service.

Tests GPT-4o integration with mocked OpenAI API calls.
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from app.services.gpt_service import GPTService
from app.models.trading import Signal, SignalSide


class TestGPTService:
    """Test suite for GPT Service."""
    
    def test_init(self, db_session):
        """Test service initialization."""
        service = GPTService(db_session)
        assert service.db == db_session
    
    # Signal Evaluation Tests
    
    @patch('openai.ChatCompletion.create')
    def test_evaluate_signal_approve(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test GPT approves signal with high confidence."""
        # Mock OpenAI API response
        mock_openai.return_value = mock_gpt_response_approve
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should approve with high confidence
        assert approved == True
        assert confidence >= 0.85
        assert details['decision'] == "APPROVE"
        assert details['reasoning'] is not None
        assert len(details['reasoning']) > 0
        
        # Verify OpenAI API was called
        mock_openai.assert_called_once()
        call_args = mock_openai.call_args
        assert call_args[1]['model'] == 'gpt-4o'
        assert len(call_args[1]['messages']) > 0
    
    @patch('openai.ChatCompletion.create')
    def test_evaluate_signal_reject(
        self,
        mock_openai,
        db_session,
        sample_short_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_reject,
    ):
        """Test GPT rejects signal with low confidence."""
        mock_openai.return_value = mock_gpt_response_reject
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_short_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should reject
        assert approved == False
        assert confidence < 0.85
        assert details['decision'] == "REJECT"
        assert details['reasoning'] is not None
    
    @patch('openai.ChatCompletion.create')
    def test_evaluate_signal_low_confidence(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_low_confidence,
    ):
        """Test GPT rejects signal when confidence is below threshold."""
        mock_openai.return_value = mock_gpt_response_low_confidence
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should reject due to low confidence (0.78 < 0.85)
        assert approved == False
        assert confidence == 0.78
        assert confidence < 0.85
    
    # Prompt Building Tests
    
    @patch('openai.ChatCompletion.create')
    def test_prompt_includes_signal_info(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test that prompt includes all signal information."""
        mock_openai.return_value = mock_gpt_response_approve
        
        service = GPTService(db_session)
        service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Get the prompt from the API call
        call_args = mock_openai.call_args
        messages = call_args[1]['messages']
        prompt = messages[-1]['content']
        
        # Verify signal info is included
        assert sample_long_signal.symbol in prompt
        assert sample_long_signal.side.value in prompt
        assert str(sample_long_signal.entry_price) in prompt
        assert str(sample_long_signal.stop_loss) in prompt
        assert str(sample_long_signal.take_profit_1) in prompt
        assert str(sample_long_signal.leverage) in prompt
    
    @patch('openai.ChatCompletion.create')
    def test_prompt_includes_trader_info(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test that prompt includes trader performance metrics."""
        mock_openai.return_value = mock_gpt_response_approve
        
        service = GPTService(db_session)
        service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        call_args = mock_openai.call_args
        messages = call_args[1]['messages']
        prompt = messages[-1]['content']
        
        # Verify trader info is included
        assert sample_trader.nickname in prompt
        assert str(sample_trader.roi) in prompt
        assert str(sample_trader.win_rate) in prompt
        assert str(sample_trader.total_trades) in prompt
    
    @patch('openai.ChatCompletion.create')
    def test_prompt_includes_ta_results(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test that prompt includes TA prefilter results."""
        mock_openai.return_value = mock_gpt_response_approve
        
        service = GPTService(db_session)
        service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        call_args = mock_openai.call_args
        messages = call_args[1]['messages']
        prompt = messages[-1]['content']
        
        # Verify TA results are included
        assert "RSI" in prompt
        assert "EMA200" in prompt
        assert "ATR" in prompt
        assert str(mock_ta_results_passed['checks']['rsi']['value']) in prompt
    
    # Response Parsing Tests
    
    @patch('openai.ChatCompletion.create')
    def test_parse_valid_json_response(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test parsing of valid JSON response from GPT."""
        mock_openai.return_value = mock_gpt_response_approve
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Verify parsed values
        assert isinstance(approved, bool)
        assert isinstance(confidence, float)
        assert isinstance(details, dict)
        assert 'decision' in details
        assert 'confidence' in details
        assert 'reasoning' in details
    
    @patch('openai.ChatCompletion.create')
    def test_handle_invalid_json_response(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test handling of invalid JSON response from GPT."""
        # Mock invalid JSON response
        invalid_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "This is not valid JSON"
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = invalid_response
        
        service = GPTService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(
                sample_long_signal,
                sample_trader,
                mock_ta_results_passed,
            )
        
        assert "json" in str(exc_info.value).lower() or "parse" in str(exc_info.value).lower()
    
    @patch('openai.ChatCompletion.create')
    def test_handle_missing_fields_in_response(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test handling of response with missing required fields."""
        # Mock response with missing 'confidence' field
        incomplete_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": '{"decision": "APPROVE", "reasoning": "Good signal"}'
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = incomplete_response
        
        service = GPTService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(
                sample_long_signal,
                sample_trader,
                mock_ta_results_passed,
            )
        
        assert "confidence" in str(exc_info.value).lower() or "missing" in str(exc_info.value).lower()
    
    # Configuration Tests
    
    @patch('openai.ChatCompletion.create')
    def test_custom_confidence_threshold(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_low_confidence,
    ):
        """Test evaluation with custom confidence threshold."""
        mock_openai.return_value = mock_gpt_response_low_confidence
        
        # Custom config with lower threshold
        config = {
            "min_confidence": 0.70,  # Lower than default 0.85
        }
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
            config=config,
        )
        
        # Should approve with lower threshold (0.78 >= 0.70)
        assert approved == True
        assert confidence == 0.78
        assert details['min_confidence'] == 0.70
    
    @patch('openai.ChatCompletion.create')
    def test_custom_model_parameters(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
        mock_gpt_response_approve,
    ):
        """Test evaluation with custom model parameters."""
        mock_openai.return_value = mock_gpt_response_approve
        
        config = {
            "model": "gpt-4o-mini",
            "temperature": 0.5,
            "max_tokens": 500,
        }
        
        service = GPTService(db_session)
        service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
            config=config,
        )
        
        # Verify custom parameters were used
        call_args = mock_openai.call_args
        assert call_args[1]['model'] == 'gpt-4o-mini'
        assert call_args[1]['temperature'] == 0.5
        assert call_args[1]['max_tokens'] == 500
    
    # Error Handling Tests
    
    @patch('openai.ChatCompletion.create')
    def test_openai_api_error(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test handling of OpenAI API errors."""
        # Simulate API error
        mock_openai.side_effect = Exception("OpenAI API error: Rate limit exceeded")
        
        service = GPTService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(
                sample_long_signal,
                sample_trader,
                mock_ta_results_passed,
            )
        
        assert "OpenAI API error" in str(exc_info.value)
    
    @patch('openai.ChatCompletion.create')
    def test_timeout_error(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test handling of API timeout."""
        import openai
        mock_openai.side_effect = openai.error.Timeout("Request timed out")
        
        service = GPTService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.evaluate_signal(
                sample_long_signal,
                sample_trader,
                mock_ta_results_passed,
            )
        
        assert "timeout" in str(exc_info.value).lower()
    
    # Test Connection Method
    
    @patch('openai.ChatCompletion.create')
    def test_connection_success(self, mock_openai, db_session):
        """Test successful connection to OpenAI API."""
        mock_response = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Hello! I'm working correctly."
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = mock_response
        
        service = GPTService(db_session)
        result = service.test_connection()
        
        assert result['success'] == True
        assert result['model'] == 'gpt-4o'
        assert 'response' in result
    
    @patch('openai.ChatCompletion.create')
    def test_connection_failure(self, mock_openai, db_session):
        """Test failed connection to OpenAI API."""
        mock_openai.side_effect = Exception("Connection failed")
        
        service = GPTService(db_session)
        result = service.test_connection()
        
        assert result['success'] == False
        assert 'error' in result
        assert "Connection failed" in result['error']
    
    # Edge Cases
    
    @patch('openai.ChatCompletion.create')
    def test_confidence_exactly_at_threshold(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test evaluation when confidence is exactly at threshold."""
        # Mock response with confidence exactly 0.85
        exact_threshold_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": '{"decision": "APPROVE", "confidence": 0.85, "reasoning": "Exactly at threshold"}'
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = exact_threshold_response
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should approve (>= threshold)
        assert approved == True
        assert confidence == 0.85
    
    @patch('openai.ChatCompletion.create')
    def test_confidence_just_below_threshold(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test evaluation when confidence is just below threshold."""
        # Mock response with confidence 0.8499
        below_threshold_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": '{"decision": "APPROVE", "confidence": 0.8499, "reasoning": "Just below threshold"}'
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = below_threshold_response
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should reject (< threshold)
        assert approved == False
        assert confidence == 0.8499
    
    @patch('openai.ChatCompletion.create')
    def test_very_long_reasoning(
        self,
        mock_openai,
        db_session,
        sample_long_signal,
        sample_trader,
        mock_ta_results_passed,
    ):
        """Test handling of very long reasoning text."""
        long_reasoning = "This is a very detailed analysis. " * 100  # 500+ words
        
        long_reasoning_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1640000000,
            "model": "gpt-4o",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": json.dumps({
                            "decision": "APPROVE",
                            "confidence": 0.90,
                            "reasoning": long_reasoning
                        })
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        mock_openai.return_value = long_reasoning_response
        
        service = GPTService(db_session)
        approved, confidence, details = service.evaluate_signal(
            sample_long_signal,
            sample_trader,
            mock_ta_results_passed,
        )
        
        # Should handle long reasoning
        assert approved == True
        assert len(details['reasoning']) > 1000
