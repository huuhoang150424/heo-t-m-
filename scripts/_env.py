"""Tự chạy lại script bằng môi trường Python có đủ thư viện (dùng chung venv với skill horror-story-2d nếu có)."""
import importlib.util, os, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.dirname(SKILL)


def ensure(modules, venv_names):
    """Thiếu module → tìm venv có sẵn (SKILL/<venv>, rồi skill horror-story-2d/<venv>) và chạy lại bằng python đó."""
    if all(importlib.util.find_spec(m) for m in modules):
        return
    if os.environ.get("_BB_REEXEC"):
        sys.exit(f"Thiếu thư viện {modules}. Xem 'Cài đặt' trong SKILL.md.")
    for v in venv_names:
        for root in (SKILL, os.path.join(SKILLS, "horror-story-2d")):
            py = os.path.join(root, v, "bin", "python")
            if os.path.exists(py):
                os.environ["_BB_REEXEC"] = "1"
                os.execv(py, [py] + sys.argv)
    sys.exit(f"Thiếu thư viện {modules} và không thấy venv {venv_names}. Xem 'Cài đặt' trong SKILL.md.")
