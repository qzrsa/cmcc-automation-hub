"""整合点回归：三个上游来源在同一应用内的边界行为。"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cmcc_flow
import cmcc_session
import cmcc_sign
from cmcc_app import models, results, worker


class IntegrationTests(unittest.TestCase):
    def test_session_state_is_stored_in_data_volume(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {"CMCC_DATA_DIR": root}):
            expected = Path(root) / "session"
            self.assertEqual(cmcc_session.profile_file("13800001234").parent, expected)
            self.assertEqual(cmcc_session.mint_state_file("13800001234").parent, expected)

    def test_flow_state_is_stored_in_data_volume(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {"CMCC_DATA_DIR": root}):
            self.assertEqual(cmcc_flow.state_file("1234").parent, Path(root) / "session")

    def test_mark_task_does_not_pollute_parent_sign_result(self):
        results.start("sign", {})
        results.mark_task("seed", "failed", "auth")
        result = results.finish(0)
        self.assertEqual(result["state"], "success")
        self.assertEqual(result["parts"]["main"]["state"], "success")

    def test_mark_task_records_direct_activity_result(self):
        results.start("seed", {})
        results.mark_task("seed", "failed", "auth")
        result = results.finish(1)
        self.assertEqual(result["state"], "failed")
        self.assertEqual(result["reason"], "auth")

    def test_new_activities_are_schedulable_but_not_in_batch(self):
        for task in ("seed", "gold", "liaoning"):
            self.assertIn(task, models.TASKS)
            self.assertIn(task, models.TASK_ORDER)
            self.assertNotIn(task, models.BATCH_TASKS)
            self.assertIn(task, worker.MODULES)

    def test_config_reads_session_template_from_file_and_env(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "config.json"
            path.write_text(json.dumps({"phone": "13800001234",
                                        "session_template": {"xk": "from-file"}}), encoding="utf-8")
            self.assertEqual(cmcc_sign.Config(str(path)).session_template["xk"], "from-file")
            with patch.dict(os.environ, {"CMCC_SESSION_TEMPLATE": '{"xk":"from-env"}'}):
                self.assertEqual(cmcc_sign.Config(str(path)).session_template["xk"], "from-env")

    def test_notification_summary_keeps_only_key_lines(self):
        text = cmcc_sign.summarize(["签到成功", "[奖励] 领到 2元话费券",
                                    "[任务] 完成 5 项", "[拓展] 失败: 系统繁忙"])
        self.assertIn("领到", text)
        self.assertIn("失败", text)
        self.assertNotIn("完成 5 项", text)
        self.assertIn("完整清单见日志", text)


if __name__ == "__main__":
    unittest.main()
