#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""国内电商与直播财税合规专题 · 矩阵与专家团自动安装器

用途：用户复制本技能「下载安装说明」中的提示词后，agent 会调用本脚本，
一键安装本技能（tax-ecommerce）+ 配套专家团「电商与跨境贸易税务专家团」及其成员专家（含专属专家「电商直播财税合规专家」）。

设计原则：
- 仅标准库（Python 3.8+），无第三方依赖，便于 agent 在任意环境下直接执行；
- 幂等：已装且版本一致则跳过；支持 --dry-run 预演；支持 --target 自定义目标目录；
- 优雅降级：找不到矩阵安装器/主技能时不中断，返回结构化报告 + 手动安装指引；
- 无外联：不在本脚本内下载任何资源；下载与完整性校验由 matrix.json + install_matrix.py
  承担（详见主技能 SECURITY.md）。

典型触发方式（对话中由 agent 调用）：
    python matrix_install.py
    python matrix_install.py --dry-run
    python matrix_install.py --target ~/.workbuddy
"""
import os
import sys
import json
import shutil
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_SLUG = "tax-ecommerce"
TEAM_NAME = "电商与跨境贸易税务专家团"
TEAM_POD = "expert-pod-p6"
EXPERT_AGENT = "expert-tax-ecommerce"
MAIN_SKILL_SLUG = "tax-policy-knowledge"


def find_main_skill_dir(target):
    """定位主技能 tax-policy-knowledge 的安装目录。"""
    candidates = [
        Path(target) / MAIN_SKILL_SLUG,
        Path.home() / ".workbuddy" / MAIN_SKILL_SLUG,
        Path.home() / ".skills" / MAIN_SKILL_SLUG,
    ]
    for p in candidates:
        if (p / "SKILL.md").is_file():
            return p
    return None


def find_experts_build(target):
    """定位 experts_build 目录（含 agents/ 与 teams/）。"""
    main_dir = find_main_skill_dir(target)
    candidates = [
        Path(HERE) / "experts_build",
        main_dir / "experts_build" if main_dir else None,
        Path(target) / "experts_build",
    ]
    for p in candidates:
        if p and p.is_dir() and (p / "agents").is_dir():
            return p
    return None


def import_register(experts_build):
    """导入 register_local_experts 注册契约；找不到则返回 None。"""
    if not experts_build:
        return None
    scripts_dir = str(experts_build / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    try:
        import register_local_experts as R
        return R
    except Exception:
        return None


def register_one_pkg(pkg_dir, marketplace_dir, register_mod, dry_run=False):
    """注册单个专家/团队包，返回状态字符串。"""
    try:
        result = register_mod.register_one(pkg_dir, marketplace_dir, dry_run=dry_run)
        return result or "unknown"
    except Exception as e:
        return "fail:%s" % str(e)[:80]


def install(target=None, dry_run=False, verbose=True):
    """执行安装：本技能（若已就位则跳过）+ 配套专家 + 配套专家团。"""
    target = target or str(Path.home() / ".workbuddy")
    marketplace_dir = str(Path(target) / "my-experts" / "marketplace")
    if not verbose:
        def _print(*_): pass
    else:
        _print = print

    report = {
        "skill": SKILL_SLUG,
        "skill_status": "unknown",
        "expert": EXPERT_AGENT,
        "expert_status": "unknown",
        "team": TEAM_POD,
        "team_status": "unknown",
        "marketplace_dir": marketplace_dir,
        "dry_run": dry_run,
        "errors": [],
    }

    skill_md = os.path.join(HERE, "SKILL.md")
    if os.path.isfile(skill_md):
        report["skill_status"] = "present"
        _print("[skill] %s 已就位: %s" % (SKILL_SLUG, HERE))
    else:
        report["skill_status"] = "missing"
        report["errors"].append("SKILL.md not found in script dir")
        _print("[warn] %s 未在脚本目录找到 SKILL.md" % SKILL_SLUG)

    if not EXPERT_AGENT and not TEAM_POD:
        _print("[info] 本技能未绑定专属专家与专家团，仅完成技能就位校验")
        _print("-" * 56)
        _print("安装摘要（dry_run=%s）：" % dry_run)
        _print("  skill : %s -> %s" % (SKILL_SLUG, report["skill_status"]))
        _print("=" * 56)
        return report

    experts_build = find_experts_build(target)
    if not experts_build:
        report["errors"].append("experts_build not found; expert/team install skipped")
        _print("[warn] 未找到 experts_build 目录（主技能未安装或环境受限）")
        _print("       → 专家与专家团注册已跳过；本技能就位可独立使用")
        _print("       → 手动方案：请对话中说「安装完整财税技能矩阵」触发主技能矩阵安装器")
        return report

    register_mod = import_register(experts_build)
    if not register_mod:
        report["errors"].append("register_local_experts module not importable")
        _print("[warn] register_local_experts 不可用；专家/团队注册跳过")
        return report

    if EXPERT_AGENT:
        agent_pkg = Path(experts_build) / "agents" / EXPERT_AGENT
        if agent_pkg.is_dir():
            r = register_one_pkg(str(agent_pkg), marketplace_dir, register_mod, dry_run)
            report["expert_status"] = r
            _print("[agent] %s -> %s" % (EXPERT_AGENT, r))
        else:
            report["expert_status"] = "missing"
            report["errors"].append("agent pkg missing: %s" % agent_pkg)
            _print("[miss] 专家包缺失: %s" % agent_pkg)
    else:
        report["expert_status"] = "not-bound"

    if TEAM_POD:
        team_pkg = Path(experts_build) / "teams" / TEAM_POD
        if team_pkg.is_dir():
            r = register_one_pkg(str(team_pkg), marketplace_dir, register_mod, dry_run)
            report["team_status"] = r
            _print("[team]  %s -> %s" % (TEAM_POD, r))
        else:
            report["team_status"] = "missing"
            report["errors"].append("team pkg missing: %s" % team_pkg)
            _print("[miss] 团队包缺失: %s" % team_pkg)
    else:
        report["team_status"] = "not-bound"

    _print("-" * 56)
    _print("安装摘要（dry_run=%s）：" % dry_run)
    _print("  skill : %s -> %s" % (SKILL_SLUG, report["skill_status"]))
    _print("  expert: %s -> %s" % (EXPERT_AGENT, report["expert_status"]))
    _print("  team  : %s -> %s" % (TEAM_POD, report["team_status"]))
    if report["errors"]:
        _print("  errors: %d" % len(report["errors"]))
        for e in report["errors"]:
            _print("    - %s" % e)
    _print("=" * 56)
    return report


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="国内电商与直播财税合规专题 · 矩阵与专家团安装器")
    ap.add_argument("--target", default=None, help="目标目录（默认 ~/.workbuddy）")
    ap.add_argument("--dry-run", action="store_true", help="仅预演，不实际写入")
    args = ap.parse_args()
    rep = install(target=args.target, dry_run=args.dry_run, verbose=True)
    print("")
    print("RESULT_JSON=" + json.dumps(rep, ensure_ascii=False))
