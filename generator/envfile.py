"""极简 .env 载入器(不依赖第三方套件)。

读取 repo 根目录的 .env,把 KEY=VALUE 注入 os.environ。
**已存在的环境变数优先**(CI 用 GitHub Secrets 时不会被 .env 覆盖)。
import 本模组即自动载入;供本机开发填 key 用,.env 不进版控(见 .gitignore)。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path=None):
    p = path or os.path.join(_ROOT, '.env')
    if not os.path.isfile(p):
        return
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                k, v = line.split('=', 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and not os.environ.get(k):   # 不覆盖已存在的环境变数
                    os.environ[k] = v
    except Exception:  # noqa: BLE001
        pass


load()
