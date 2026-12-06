import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
from openai import BadRequestError, OpenAI

from src.transgpt.trans_chatgpt import (
    CHATGPT_6_LUNA,
    ChatgptTranslation,
    TranslationResponseError,
)
from src.transgpt.translate import CHATGPT, trans


SCHEMA = {
    "type": "object",
    "properties": {"translation": {"type": "string"}},
    "required": ["translation"],
    "additionalProperties": False,
}


class TestChatgpt(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.content = '{"translation":"艾米莉娅回过头。"}'
        self.finish_reason = "stop"
        self.refusal = None
        self.status_code = 200
        http_client = httpx.Client(transport=httpx.MockTransport(self.respond))
        self.addCleanup(http_client.close)
        patchers = (
            patch.dict(os.environ, {
                "OPENAI_BASE_URL": "https://translation.example.test/v1",
                "PY_TRANSGPT_MODEL": "",
            }),
            patch(
                "src.transgpt.trans_chatgpt.OpenAI",
                side_effect=lambda api_key, **kwargs: OpenAI(api_key=api_key, http_client=http_client),
            ),
            patch("src.transgpt._trans_base.time.sleep"),
        )
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def respond(self, request):
        self.assertEqual(request.url.path, "/v1/chat/completions")
        self.requests.append(json.loads(request.content))
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"error": {"message": "Invalid request"}})
        return httpx.Response(200, json={
            "id": "test-completion",
            "created": 1,
            "model": self.requests[-1]["model"],
            "object": "chat.completion",
            "choices": [{
                "index": 0,
                "finish_reason": self.finish_reason,
                "message": {"role": "assistant", "content": self.content, "refusal": self.refusal},
            }],
        })

    def test_model_id_is_forwarded_and_overrides_environment(self):
        self.content = "艾米莉娅"
        with patch.dict(os.environ, {"PY_TRANSGPT_MODEL": "env-model"}):
            result = trans("エミリア", "", "fake-key", platform=CHATGPT, args={
                "openai_model": "new-provider-model-2030",
            })
            ChatgptTranslation("fake-key").translate("エミリア")
        ChatgptTranslation("fake-key").translate("エミリア")
        self.assertEqual(result, self.content)
        self.assertEqual([r["model"] for r in self.requests], [
            "new-provider-model-2030", "env-model", CHATGPT_6_LUNA,
        ])
        self.assertNotIn("response_format", self.requests[0])

    def test_plain_text_preserves_chunking(self):
        self.content = "译文"
        result = trans("あい\nうえ", "", "fake-key", platform=CHATGPT, cut_len=2)
        self.assertEqual(result, "译文\n\n译文")
        self.assertEqual([r["messages"][-1]["content"] for r in self.requests], ["あい", "うえ"])

    def test_generation_options_are_forwarded(self):
        trans("エミリア", "", "fake-key", platform=CHATGPT, args={
            "max_completion_tokens": 16_384, "reasoning_effort": "none",
        })
        self.assertEqual(self.requests[0]["max_completion_tokens"], 16_384)
        self.assertEqual(self.requests[0]["reasoning_effort"], "none")

    def test_strict_schema_keeps_input_whole_and_writes_one_object(self):
        source = "エミリア\n\n振り向いた。"
        with TemporaryDirectory() as directory:
            target = Path(directory) / "translation.json"
            target.write_text("previous output", encoding="utf-8")
            result = trans(source, "", "fake-key", platform=CHATGPT, cut_len=1, savepath=target,
                           args={"json_schema": SCHEMA})
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), json.loads(result))
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.requests[0]["messages"][-1]["content"], source)
        self.assertEqual(self.requests[0]["response_format"], {
            "type": "json_schema",
            "json_schema": {"name": "translation_result", "strict": True, "schema": SCHEMA},
        })

    def test_legacy_format_is_forwarded_and_json_instruction_is_added(self):
        response_format = {"type": "json_object"}
        client = ChatgptTranslation("fake-key", response_format=response_format)
        self.assertEqual(client.translate("エミリア", args={"role": "Translate to Chinese."}), self.content)
        request = self.requests[0]
        self.assertEqual(request["response_format"], response_format)
        self.assertIn("Translate to Chinese.", request["messages"][0]["content"])
        self.assertIn("JSON", request["messages"][0]["content"])

    def test_invalid_structured_responses_leave_previous_file_intact(self):
        client = ChatgptTranslation("fake-key", json_schema=SCHEMA)
        with TemporaryDirectory() as directory:
            target = Path(directory) / "translation.json"
            target.write_text("previous output", encoding="utf-8")
            cases = [
                ('{"translation":', "stop", None, "无效 JSON"),
                ('{"translation":NaN}', "stop", None, "无效 JSON"),
                ("[]", "stop", None, "必须是对象"),
                ('{"translation":42}', "stop", None, "schema"),
                ('{"translation":"译文","extra":true}', "stop", None, "schema"),
                ("{}", "stop", None, "schema"),
                ('{"translation":"译文"}', "length", None, "length"),
                (None, "content_filter", None, "content_filter"),
                (None, "stop", "refusal", "拒绝"),
                (" ", "stop", None, "空译文"),
            ]
            for content, finish, refusal, message in cases:
                with self.subTest(message=message):
                    self.content, self.finish_reason, self.refusal = content, finish, refusal
                    with self.assertRaisesRegex(TranslationResponseError, message):
                        client.translate("エミリア", savepath=target)
                    self.assertEqual(target.read_text(encoding="utf-8"), "previous output")

    def test_replacing_json_file_failure_cleans_up_temporary_file(self):
        client = ChatgptTranslation("fake-key", json_schema=SCHEMA)
        with TemporaryDirectory() as directory:
            target = Path(directory) / "translation.json"
            target.write_text("previous output", encoding="utf-8")
            with patch("src.transgpt.trans_chatgpt.os.replace", side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    client.translate("エミリア", savepath=target)
            self.assertEqual(target.read_text(encoding="utf-8"), "previous output")
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_sdk_bad_request_propagates_without_repeating_request(self):
        self.status_code = 400
        client = ChatgptTranslation("fake-key")
        with self.assertRaises(BadRequestError):
            client.translate("エミリア")
        self.assertEqual(len(self.requests), 1)
