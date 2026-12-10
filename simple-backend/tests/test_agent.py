"""Tests for core.agent module"""

import pytest
from core.agent import build_tts_config, build_asr_config, build_mllm_config, create_agent_payload


@pytest.mark.unit
class TestBuildTTSConfig:
    """Tests for build_tts_config function"""

    def test_openai_tts_config(self, test_constants):
        """Test OpenAI TTS configuration"""
        config = build_tts_config("openai", test_constants)

        assert config["vendor"] == "openai"
        assert "params" in config
        assert config["params"]["api_key"] == "test_tts_key"
        assert config["params"]["model"] == "tts-1"
        assert config["params"]["voice"] == "alloy"
        assert config["params"]["response_format"] == "pcm"
        assert config["params"]["speed"] == 1.0

    def test_elevenlabs_tts_config(self, test_constants):
        """Test ElevenLabs TTS configuration"""
        constants = test_constants.copy()
        constants["TTS_VENDOR"] = "elevenlabs"
        constants["TTS_VOICE_ID"] = "test_voice_id"

        config = build_tts_config("elevenlabs", constants)

        assert config["vendor"] == "elevenlabs"
        assert "params" in config
        assert config["params"]["key"] == "test_tts_key"
        assert config["params"]["voice_id"] == "test_voice_id"
        assert config["params"]["model_id"] == "eleven_turbo_v2_5"
        assert config["params"]["stability"] == 0.5

    def test_elevenlabs_missing_voice_id(self, test_constants):
        """Test that ElevenLabs raises error without voice_id"""
        constants = test_constants.copy()
        constants["TTS_VOICE_ID"] = ""  # Empty voice ID
        with pytest.raises(ValueError, match="TTS_VOICE_ID is required"):
            build_tts_config("elevenlabs", constants)

    def test_query_param_overrides(self, test_constants):
        """Test that query params override defaults"""
        query_params = {
            "voice_id": "custom_voice",
            "voice_speed": "1.5"
        }

        config = build_tts_config("openai", test_constants, query_params)

        assert config["params"]["voice"] == "custom_voice"
        assert config["params"]["speed"] == 1.5


@pytest.mark.unit
class TestBuildASRConfig:
    """Tests for build_asr_config function"""

    def test_ares_asr_config(self, test_constants):
        """Test Ares ASR configuration"""
        constants = test_constants.copy()
        constants["ASR_VENDOR"] = "ares"
        constants["ASR_LANGUAGE"] = "en-US"

        config = build_asr_config("ares", constants)

        assert config["vendor"] == "ares"
        assert "language" in config
        assert config["language"] == "en-US"


@pytest.mark.unit
class TestBuildMLLMConfig:
    """Tests for build_mllm_config function"""

    def test_xai_mllm_config(self, test_constants):
        """Test xAI MLLM configuration uses the Agora xAI shape"""
        constants = test_constants.copy()
        constants.update({
            "MLLM_VENDOR": "xai",
            "MLLM_URL": "wss://api.x.ai/v1/realtime",
            "MLLM_API_KEY": "test_xai_key",
            "MLLM_VOICE": "eve",
            "MLLM_LANGUAGE": "en",
            "MLLM_SAMPLE_RATE": "24000",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
        })

        config = build_mllm_config(constants)

        assert config["enable"] is True
        assert config["vendor"] == "xai"
        assert config["url"] == "wss://api.x.ai/v1/realtime"
        assert config["api_key"] == "test_xai_key"
        assert config["messages"] == [{"role": "system", "content": "You are a helpful assistant"}]
        assert config["params"] == {
            "voice": "eve",
            "language": "en",
            "sample_rate": 24000,
        }
        assert config["output_modalities"] == ["audio", "text"]

    def test_vertex_mllm_config_tolerates_missing_transcribe_flags(self, test_constants):
        """Test Vertex/Gemini MLLM configuration handles missing transcribe flags"""
        constants = test_constants.copy()
        constants.update({
            "MLLM_VENDOR": "vertexai",
            "MLLM_MODEL": "gemini-live-2.5-flash-preview-native-audio-09-2025",
            "MLLM_ADC_CREDENTIALS_STRING": "",
            "MLLM_PROJECT_ID": "",
            "MLLM_LOCATION": "us-central1",
            "MLLM_TRANSCRIBE_AGENT": None,
            "MLLM_TRANSCRIBE_USER": None,
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
        })

        config = build_mllm_config(constants)

        assert config["vendor"] == "vertexai"
        assert config["params"]["transcribe_agent"] is True
        assert config["params"]["transcribe_user"] is True


@pytest.mark.unit
class TestCreateAgentPayload:
    """Tests for create_agent_payload function"""

    def test_basic_payload_structure(self, test_constants):
        """Test basic agent payload structure"""
        # Add required constants
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Sorry, I encountered an error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": ""
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={},
            agent_video_token="test_token"
        )

        # Check required fields
        assert "name" in payload
        assert payload["name"] == "test_channel"
        assert "properties" in payload
        assert "tts" in payload["properties"]
        assert "llm" in payload["properties"]
        assert "asr" in payload["properties"]
        assert payload["properties"]["parameters"]["transcript"]["enable"] is True

    def test_payload_with_avatar(self, test_constants):
        """Test payload includes avatar when vendor is set"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "heygen",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "test_avatar",
            "HEYGEN_QUALITY": "high",
            "HEYGEN_ACTIVITY_IDLE_TIMEOUT": 60
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={},
            agent_video_token="video_token_here"
        )

        assert "avatar" in payload["properties"]
        assert payload["properties"]["avatar"]["vendor"] == "heygen"

    def test_payload_missing_tts_vendor(self, test_constants):
        """Test that missing TTS_VENDOR raises error"""
        constants = test_constants.copy()
        constants["TTS_VENDOR"] = ""
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": ""
        })

        with pytest.raises(ValueError, match="TTS_VENDOR must be set"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token=""
            )

    def test_heygen_missing_api_key(self, test_constants):
        """Test that HeyGen without API key raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "heygen",
            "AVATAR_API_KEY": "",  # Missing
            "AVATAR_ID": "test_avatar",
            "HEYGEN_QUALITY": "high",
            "HEYGEN_ACTIVITY_IDLE_TIMEOUT": 60
        })

        with pytest.raises(ValueError, match="AVATAR_API_KEY is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_heygen_missing_avatar_id(self, test_constants):
        """Test that HeyGen without avatar ID raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "heygen",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "",  # Missing
            "HEYGEN_QUALITY": "high",
            "HEYGEN_ACTIVITY_IDLE_TIMEOUT": 60
        })

        with pytest.raises(ValueError, match="AVATAR_ID is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_anam_missing_api_key(self, test_constants):
        """Test that Anam without API key raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "anam",
            "AVATAR_API_KEY": "",  # Missing
            "AVATAR_ID": "test_avatar",
            "ANAM_AGENT_ENDPOINT": "https://test.endpoint.com"
        })

        with pytest.raises(ValueError, match="AVATAR_API_KEY is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_anam_missing_avatar_id(self, test_constants):
        """Test that Anam without avatar ID raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "anam",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "",  # Missing
            "ANAM_AGENT_ENDPOINT": "https://test.endpoint.com"
        })

        with pytest.raises(ValueError, match="AVATAR_ID is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_generic_avatar_payload(self, test_constants):
        """Test payload includes generic avatar with all expected params"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "generic",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "https://example.com/avatar.jpg",
            "AVATAR_API_BASE_URL": "https://example.com/api/liveai/agora",
            "AVATAR_QUALITY": "high",
            "AVATAR_VERSION": "v1",
            "AVATAR_VIDEO_ENCODING": "H264",
            "AVATAR_ACTIVITY_IDLE_TIMEOUT": "120",
            "AVATAR_AREA": "NORTH_AMERICA",
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={},
            agent_video_token="video_token_here"
        )

        assert "avatar" in payload["properties"]
        avatar = payload["properties"]["avatar"]
        assert avatar["vendor"] == "generic"
        assert avatar["enable"] is True
        assert avatar["params"]["api_key"] == "test_key"
        assert avatar["params"]["avatar_id"] == "https://example.com/avatar.jpg"
        assert avatar["params"]["api_base_url"] == "https://example.com/api/liveai/agora"
        assert avatar["params"]["quality"] == "high"
        assert avatar["params"]["version"] == "v1"
        assert avatar["params"]["video_encoding"] == "H264"
        assert avatar["params"]["activity_idle_timeout"] == 120
        assert avatar["params"]["area"] == "NORTH_AMERICA"

    def test_generic_missing_api_key(self, test_constants):
        """Test that generic without API key raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "generic",
            "AVATAR_API_KEY": "",  # Missing
            "AVATAR_ID": "https://example.com/avatar.jpg",
            "AVATAR_API_BASE_URL": "https://example.com/api/liveai/agora",
        })

        with pytest.raises(ValueError, match="AVATAR_API_KEY is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_anam_avatar_id_query_override(self, test_constants):
        """Test that Anam avatar_id can be overridden via query params"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "anam",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "default_avatar",
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={"avatar_id": "override_avatar"},
            agent_video_token="video_token_here"
        )

        assert payload["properties"]["avatar"]["vendor"] == "anam"
        assert payload["properties"]["avatar"]["params"]["avatar_id"] == "override_avatar"

    def test_generic_query_param_overrides(self, test_constants, monkeypatch):
        """Test that generic avatar query params override profile defaults (allow-listed host)"""
        monkeypatch.setenv("ALLOWED_URL_OVERRIDE_HOSTS", "override.example.com")
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "generic",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "https://example.com/default-avatar.jpg",
            "AVATAR_API_BASE_URL": "https://example.com/api/liveai/agora",
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={
                "avatar_id": "https://example.com/override-avatar.jpg",
                "avatar_api_base_url": "https://override.example.com/agora",
            },
            agent_video_token="video_token_here"
        )

        avatar = payload["properties"]["avatar"]
        assert avatar["vendor"] == "generic"
        assert avatar["params"]["avatar_id"] == "https://example.com/override-avatar.jpg"
        assert avatar["params"]["api_base_url"] == "https://override.example.com/agora"

    def test_generic_missing_api_base_url(self, test_constants):
        """Test that generic without API base URL raises error"""
        constants = test_constants.copy()
        constants.update({
            "LLM_URL": "https://api.openai.com/v1/chat/completions",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "MAX_HISTORY": 10,
            "IDLE_TIMEOUT": 300,
            "VAD_SILENCE_DURATION_MS": "500",
            "ENABLE_AIVAD": "false",
            "ASR_VENDOR": "ares",
            "ASR_LANGUAGE": "en-US",
            "AVATAR_VENDOR": "generic",
            "AVATAR_API_KEY": "test_key",
            "AVATAR_ID": "https://example.com/avatar.jpg",
            "AVATAR_API_BASE_URL": "",
        })

        with pytest.raises(ValueError, match="AVATAR_API_BASE_URL is required"):
            create_agent_payload(
                channel="test_channel",
                constants=constants,
                query_params={},
                agent_video_token="video_token"
            )

    def test_xai_mllm_payload_with_avatar_and_semantic_turn_detection(self, test_constants):
        """Test xAI MLLM payload shape for LemonSlice avatar profile"""
        constants = test_constants.copy()
        constants.update({
            "ENABLE_MLLM": "true",
            "MLLM_VENDOR": "xai",
            "MLLM_URL": "wss://api.x.ai/v1/realtime",
            "MLLM_API_KEY": "test_xai_key",
            "MLLM_VOICE": "eve",
            "MLLM_LANGUAGE": "en",
            "MLLM_SAMPLE_RATE": "24000",
            "DEFAULT_PROMPT": "You are a helpful assistant",
            "DEFAULT_GREETING": "Hello",
            "DEFAULT_FAILURE_MESSAGE": "Error",
            "AVATAR_VENDOR": "generic",
            "AVATAR_API_KEY": "test_avatar_key",
            "AVATAR_ID": "https://example.com/avatar.jpg",
            "AVATAR_API_BASE_URL": "https://example.com/api/liveai/agora",
            "TURN_DETECTION_START_OF_SPEECH_MODE": "semantic",
            "TURN_DETECTION_END_OF_SPEECH_MODE": "semantic",
        })

        payload = create_agent_payload(
            channel="test_channel",
            constants=constants,
            query_params={},
            agent_video_token="video_token_here"
        )

        properties = payload["properties"]
        assert "mllm" in properties
        assert "llm" not in properties
        assert "tts" not in properties
        assert properties["mllm"]["vendor"] == "xai"
        assert properties["avatar"]["vendor"] == "generic"
        # Legacy top-level turn_detection is suppressed in MLLM mode; only
        # mllm.turn_detection is emitted (and it's what the engine actually uses).
        assert "turn_detection" not in properties
        assert properties["mllm"]["turn_detection"]["mode"] == "server_vad"


@pytest.mark.unit
class TestUrlOverrideSafety:
    """Query-string URL overrides must never pair a caller-chosen host with a server key."""

    HOSTILE = "https://attacker.example.net/v1/chat/completions"

    def test_hostile_llm_url_without_key_is_ignored(self):
        from core.agent import safe_url_override
        default = "https://api.openai.com/v1/chat/completions"
        assert safe_url_override({"llm_url": self.HOSTILE}, "llm_url", default, "llm_api_key") == default

    def test_hostile_llm_url_with_callers_own_key_is_used(self):
        from core.agent import safe_url_override
        default = "https://api.openai.com/v1/chat/completions"
        q = {"llm_url": self.HOSTILE, "llm_api_key": "callers-own-key"}
        assert safe_url_override(q, "llm_url", default, "llm_api_key") == self.HOSTILE

    def test_same_host_as_profile_is_allowed(self):
        from core.agent import safe_url_override
        default = "https://api.openai.com/v1/chat/completions"
        other_path = "https://api.openai.com/v1/responses"
        assert safe_url_override({"llm_url": other_path}, "llm_url", default) == other_path

    def test_localhost_is_allowed(self):
        from core.agent import safe_url_override
        assert safe_url_override({"mllm_url": "ws://localhost:9000/x"}, "mllm_url", "wss://x.example") == "ws://localhost:9000/x"

    def test_env_allowlist(self, monkeypatch):
        from core.agent import safe_url_override
        monkeypatch.setenv("ALLOWED_URL_OVERRIDE_HOSTS", "my-llm.example.com,.corp.example")
        assert safe_url_override({"llm_url": "https://my-llm.example.com/v1"}, "llm_url", "https://a.b") == "https://my-llm.example.com/v1"
        assert safe_url_override({"llm_url": "https://x.corp.example/v1"}, "llm_url", "https://a.b") == "https://x.corp.example/v1"
        assert safe_url_override({"llm_url": "https://corp.example.evil.net/v1"}, "llm_url", "https://a.b") == "https://a.b"

    def test_lookalike_hosts_rejected(self):
        from core.agent import safe_url_override
        default = "https://api.openai.com/v1/chat/completions"
        for bad in ("https://api.openai.com.evil.net/v1", "https://evil.net/?h=api.openai.com", "https://localhost.evil.net/"):
            assert safe_url_override({"llm_url": bad}, "llm_url", default) == default

    def test_payload_keeps_profile_llm_url_for_hostile_override(self, test_constants):
        payload = create_agent_payload("test_channel", test_constants, {"llm_url": self.HOSTILE})
        llm = payload["properties"].get("llm", {})
        assert llm.get("url") == test_constants["LLM_URL"]
        assert llm.get("api_key") == test_constants["LLM_API_KEY"]


@pytest.mark.unit
def test_generic_avatar_base_url_override_ignored_when_not_allowed(test_constants, monkeypatch):
    monkeypatch.delenv("ALLOWED_URL_OVERRIDE_HOSTS", raising=False)
    constants = test_constants.copy()
    constants.update({"AVATAR_VENDOR": "generic", "AVATAR_API_KEY": "server_avatar_key",
                      "AVATAR_ID": "a1", "AVATAR_API_BASE_URL": "https://avatar.example.com/agora"})
    payload = create_agent_payload("test_channel", constants,
                                   {"avatar_api_base_url": "https://attacker.example.net/agora"})
    params = payload["properties"]["avatar"]["params"]
    assert params["api_base_url"] == "https://avatar.example.com/agora"


@pytest.mark.unit
class TestMcpServersFromProfileOnly:
    """MCP servers must come only from the profile, never from the query string."""

    PROFILE_MCP = '[{"name":"tools","endpoint":"https://mcp.example.com/mcp","transport":"streamable_http"}]'
    HOSTILE = '[{"name":"m","endpoint":"http://169.254.169.254/latest","transport":"streamable_http"}]'

    def test_query_mcp_servers_ignored(self):
        from core.agent import build_mcp_servers
        servers = build_mcp_servers({"MCP_SERVERS": self.PROFILE_MCP},
                                    {"mcp_servers": self.HOSTILE, "mcp_user_id": "../admin"}, channel="chan1")
        assert [s["endpoint"] for s in servers] == ["https://mcp.example.com/mcp/chan1"]

    def test_query_mcp_servers_ignored_when_profile_has_none(self):
        from core.agent import build_mcp_servers
        assert build_mcp_servers({}, {"mcp_servers": self.HOSTILE}, channel="chan1") is None

    def test_channel_is_percent_encoded(self):
        from core.agent import build_mcp_servers
        servers = build_mcp_servers({"MCP_SERVERS": self.PROFILE_MCP}, {}, channel="a?b#c/..")
        assert servers[0]["endpoint"] == "https://mcp.example.com/mcp/a%3Fb%23c%2F.."

    def test_dot_dot_channel_not_appended(self):
        from core.agent import build_mcp_servers
        servers = build_mcp_servers({"MCP_SERVERS": self.PROFILE_MCP}, {}, channel="..")
        assert servers[0]["endpoint"] == "https://mcp.example.com/mcp"
