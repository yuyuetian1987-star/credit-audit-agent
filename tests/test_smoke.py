"""无需 API Key 的项目冒烟测试。"""

from pathlib import Path
import unittest

from src.agents.credit_audit.workflow.state import STAGE_ORDER, WorkflowState


class SmokeTest(unittest.TestCase):
    def test_required_files_exist(self):
        root = Path(__file__).resolve().parents[1]
        for relative_path in (
            "README.md",
            "requirements.txt",
            "config.yaml.example",
            "data/doc_checklist.yaml",
            "data/policies/credit_policies.json",
        ):
            self.assertTrue((root / relative_path).is_file(), relative_path)

    def test_workflow_state_sequence(self):
        state = WorkflowState.INTAKE
        visited = [state]
        while state != WorkflowState.COMPLETED:
            state = state.next_state()
            visited.append(state)
        self.assertEqual(visited[: len(STAGE_ORDER) + 1], [*STAGE_ORDER, WorkflowState.COMPLETED])

if __name__ == "__main__":
    unittest.main()
