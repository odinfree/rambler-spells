#!/usr/bin/env python3
"""Executable Spell 02 runtime verification engine (v2.0).

Four focused, zero-dependency checks that execute real artifacts instead of
trusting self-reported JSON booleans:
- mutants <spec.json>   : live post-repin mutant runner + read-only immutability
                          + benign no-op specificity check
- controls <spec.json>  : negative-control liveliness + positive-ablation
                          witness + exact-count self-excluded presence canaries
- join <spec.json>      : unique launch_id/runner_nonce/raw_log_sha256 join
                          + exact Decimal score statistic replay
- paired <pairs.json>   : paired tail regression, jitter, control drift, and
                          AB/BA order-bias gate
- selftest

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

from decimal import Decimal
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

try:
    import resource
except ImportError:  # pragma: no cover
    resource = None

CRASH_TOKENS_RE = re.compile(r"\b(SyntaxError|ImportError|NameError|TypeError)\b")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
CACHE_NAMES = {"__pycache__", ".DS_Store"}
CACHE_SUFFIXES = {".pyc", ".pyo"}


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dir_sha256(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in CACHE_NAMES or part.startswith("._") for part in rel.parts):
            continue
        if p.suffix in CACHE_SUFFIXES or not p.is_file():
            continue
        h.update(rel.as_posix().encode("utf-8") + b"\0" + p.read_bytes())
    return h.hexdigest()


def _chmod_tree_writable(root: pathlib.Path) -> None:
    if not root.exists():
        return
    for p in sorted(root.rglob("*"), reverse=True):
        try:
            p.chmod(p.stat().st_mode | stat.S_IWUSR)
        except OSError:
            pass
    try:
        root.chmod(root.stat().st_mode | stat.S_IWUSR)
    except OSError:
        pass


def _make_preexec(max_rss_mb: int):
    if max_rss_mb <= 0 or resource is None:
        return None
    limit = max_rss_mb * 1024 * 1024

    def _limit() -> None:
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    return _limit


def _run_verifier(
    argv: list[str], cwd: pathlib.Path, timeout_s: int, max_rss_mb: int
) -> tuple[int, str, str, bool]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory() as iso_tmp:
        env["TMPDIR"] = iso_tmp
        try:
            proc = subprocess.run(
                argv,
                cwd=str(cwd),
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                shell=False,
                preexec_fn=_make_preexec(max_rss_mb),
            )
            return proc.returncode, proc.stdout, proc.stderr, False
        except subprocess.TimeoutExpired:
            return -9, "", f"SUBPROCESS_TIMEOUT after {timeout_s}s", True


def _repin_manifest(work: pathlib.Path, manifest_rel: str, target_rel: str, old_sha: str) -> None:
    mpath = work / manifest_rel
    if not mpath.is_file():
        return
    new_sha = sha256_file(work / target_rel)
    text = mpath.read_text(encoding="utf-8")
    if old_sha in text:
        mpath.write_text(text.replace(old_sha, new_sha), encoding="utf-8")


def _stage_copy(
    src: pathlib.Path, dst: pathlib.Path, gen_outs: list[str], golden: list[str]
) -> None:
    shutil.copytree(src, dst)
    for rel in gen_outs:
        gp = dst / rel
        if gp.is_dir():
            shutil.rmtree(gp)
        elif gp.is_file():
            gp.unlink()
    for rel in golden:
        gp = dst / rel
        if gp.is_dir():
            for child in gp.rglob("*"):
                child.chmod(child.stat().st_mode & ~stat.S_IWUSR & ~stat.S_IWGRP & ~stat.S_IWOTH)
            gp.chmod(gp.stat().st_mode & ~stat.S_IWUSR & ~stat.S_IWGRP & ~stat.S_IWOTH)
        elif gp.is_file():
            gp.chmod(gp.stat().st_mode & ~stat.S_IWUSR & ~stat.S_IWGRP & ~stat.S_IWOTH)


def run_mutants(spec: dict) -> list[str]:
    errors: list[str] = []
    cand = pathlib.Path(spec["candidate_dir"])
    argv = list(spec["verifier_argv"])
    manifest_rel = spec.get("manifest_file")
    gen_outs = list(spec.get("generated_outputs") or [])
    golden = list(spec.get("golden_fixtures") or [])
    timeout_s = int(spec.get("timeout_s", 30))
    max_rss_mb = int(spec.get("max_rss_mb", 0))

    if not cand.is_dir():
        return [f"NOT_A_DIR: {cand}"]

    # 1. Clean run + read-only immutability check
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td) / "clean"
        _stage_copy(cand, work, gen_outs, golden)
        before = dir_sha256(work)
        rc, out, err, timed_out = _run_verifier(argv, work, timeout_s, max_rss_mb)
        after = dir_sha256(work)
        _chmod_tree_writable(work)
        if timed_out:
            errors.append(f"CLEAN_RUN_TIMEOUT: {err}")
        elif rc != 0:
            errors.append(f"CLEAN_RUN_FAILED: rc={rc} stderr={err.strip()[:160]}")
        if before != after:
            errors.append("SELF_MUTATING_VERIFIER: clean run modified audited directory")

    # 2. Benign no-op specificity check (catches hidden secondary hash checks)
    noop = spec.get("noop_edit")
    if isinstance(noop, dict):
        with tempfile.TemporaryDirectory() as td:
            work = pathlib.Path(td) / "noop"
            _stage_copy(cand, work, gen_outs, golden)
            tf = work / noop["file"]
            old_sha = sha256_file(tf)
            tf.write_text(tf.read_text(encoding="utf-8") + str(noop.get("append", "\n")), encoding="utf-8")
            if manifest_rel:
                _repin_manifest(work, manifest_rel, noop["file"], old_sha)
            rc, out, err, timed_out = _run_verifier(argv, work, timeout_s, max_rss_mb)
            _chmod_tree_writable(work)
            if timed_out or rc != 0:
                errors.append(
                    f"HIDDEN_HASH_OR_SPECIFICITY_FAIL: benign no-op failed (rc={rc}) "
                    f"stderr={err.strip()[:160]}"
                )

    # 3. Live post-repin functional mutants
    for m in spec.get("mutants") or []:
        mname = str(m.get("name", "unnamed"))
        axis = str(m.get("axis", ""))
        rel_f = str(m["file"])
        find_s = str(m["find"])
        repl_s = str(m["replace"])
        with tempfile.TemporaryDirectory() as td:
            work = pathlib.Path(td) / "mut"
            _stage_copy(cand, work, gen_outs, golden)
            tf = work / rel_f
            if not tf.is_file():
                errors.append(f"MUTANT_FILE_MISSING: {mname} ({rel_f})")
                _chmod_tree_writable(work)
                continue
            orig = tf.read_text(encoding="utf-8")
            if find_s not in orig:
                errors.append(f"MUTANT_PATTERN_NOT_FOUND: {mname} ({rel_f})")
                _chmod_tree_writable(work)
                continue
            old_sha = sha256_file(tf)
            tf.write_text(orig.replace(find_s, repl_s, 1), encoding="utf-8")

            pre_argv = m.get("pre_compile_argv")
            if pre_argv:
                prc, _, perr, pto = _run_verifier(list(pre_argv), work, timeout_s, max_rss_mb)
                if pto or prc != 0:
                    errors.append(
                        f"MUTANT_COMPILE_FAIL: {mname} failed pre-compile (rc={prc}) "
                        f"{perr.strip()[:120]}"
                    )
                    _chmod_tree_writable(work)
                    continue

            if manifest_rel and axis != "hash_spec_envelope":
                _repin_manifest(work, manifest_rel, rel_f, old_sha)

            rc, out, err, timed_out = _run_verifier(argv, work, timeout_s, max_rss_mb)
            _chmod_tree_writable(work)
            combined = f"{out}\n{err}"
            if timed_out:
                errors.append(f"MUTANT_TIMEOUT: {mname}")
                continue
            if rc == 0:
                errors.append(f"HASH_ONLY_VACUOUS_KILL: mutant '{mname}' passed rc=0 post-repin")
                continue
            if axis != "hash_spec_envelope" and CRASH_TOKENS_RE.search(err):
                errors.append(
                    f"ACCIDENTAL_CRASH_KILL: mutant '{mname}' died from syntax/import/type crash"
                )
                continue
            exp_re = m.get("expect_stderr_re")
            if exp_re and not re.search(str(exp_re), combined):
                errors.append(
                    f"WRONG_FAILURE_REASON: mutant '{mname}' lacked /{exp_re}/"
                )

    return errors


def check_controls(spec: dict, base_dir: pathlib.Path | None = None) -> list[str]:
    errors: list[str] = []
    controls = spec.get("controls")
    min_cov = float(spec.get("min_coverage", 0.5))

    if not isinstance(controls, list) or not controls:
        errors.append("EMPTY_CONTROLS: controls must be a non-empty list")
    else:
        any_witness = False
        for i, c in enumerate(controls):
            cid = str(c.get("id", f"controls[{i}]"))
            for req in ("object", "window_rows", "live_rows", "observed_uses", "source"):
                if req not in c:
                    errors.append(f"CONTROL_MISSING_FIELD: '{cid}' lacks '{req}'")
            if any(k not in c for k in ("window_rows", "live_rows", "observed_uses", "source")):
                continue
            w = int(c["window_rows"])
            live = int(c["live_rows"])
            uses = int(c["observed_uses"])
            if w <= 0 or live == 0:
                errors.append(f"VACUOUS_CONTROL: '{cid}' has live_rows={live} / window_rows={w}")
            elif (live / w) < min_cov:
                errors.append(
                    f"WEAK_CONTROL: '{cid}' coverage {live}/{w}={live/w:.3f} < {min_cov:.3f}"
                )
            if uses <= 0:
                errors.append(f"UNUSED_CONTROL_OBJECT: '{cid}' observed_uses={uses}")
            src = c.get("source") or {}
            dsha = str(src.get("dump_sha256", "")).lower()
            if not str(src.get("tool", "")).strip() or not HEX64_RE.match(dsha):
                errors.append(f"CONTROL_BAD_SOURCE: '{cid}' lacks tool or 64-hex dump_sha256")
            dpath_s = src.get("dump_path")
            if dpath_s:
                dp = pathlib.Path(str(dpath_s))
                if not dp.is_absolute() and base_dir is not None:
                    dp = base_dir / dp
                if not dp.is_file() or sha256_file(dp) != dsha:
                    errors.append(f"DUMP_SHA256_MISMATCH: '{cid}' dump '{dp}' missing or mismatched")
            if c.get("ablation_changed_output") is True:
                any_witness = True
        if not any_witness:
            errors.append(
                "MISSING_POSITIVE_ABLATION_WITNESS: at least one control must show "
                "ablation_changed_output=true"
            )

    for can in spec.get("canaries") or []:
        cname = str(can.get("name", "unnamed"))
        fpath = pathlib.Path(str(can["file"]))
        if not fpath.is_absolute() and base_dir is not None:
            fpath = base_dir / fpath
        if not fpath.is_file():
            errors.append(f"CANARY_FILE_MISSING: '{cname}' ({fpath})")
            continue
        pat = re.compile(str(can["pattern"]))
        excl = re.compile(str(can["exclude_line_re"])) if can.get("exclude_line_re") else None
        count = 0
        for line in fpath.read_text(encoding="utf-8", errors="replace").splitlines():
            if excl and excl.search(line):
                continue
            count += len(pat.findall(line))
        expected = int(can["expected_count"])
        if count != expected:
            errors.append(
                f"CANARY_COUNT_MISMATCH: '{cname}' got={count} expected={expected}"
            )

    return errors


def check_join(spec: dict, base_dir: pathlib.Path | None = None) -> list[str]:
    errors: list[str] = []
    runs = spec.get("runs")
    if not isinstance(runs, list) or not runs:
        return ["EMPTY_RUNS: runs must be a non-empty list"]

    seen_ids: set[str] = set()
    seen_nonces: set[str] = set()
    seen_digests: set[str] = set()

    for i, r in enumerate(runs):
        lid = str(r.get("launch_id", "")).strip()
        nonce = str(r.get("runner_nonce", "")).strip()
        sha = str(r.get("raw_log_sha256", "")).strip().lower()
        lp_s = str(r.get("raw_log_path", "")).strip()
        if not lid or not nonce or not HEX64_RE.match(sha) or not lp_s:
            errors.append(f"RUN_MISSING_FIELD: runs[{i}] incomplete")
            continue
        if lid in seen_ids:
            errors.append(f"DUPLICATE_LAUNCH_ID: '{lid}'")
        seen_ids.add(lid)
        if nonce in seen_nonces:
            errors.append(f"REUSED_RUNNER_NONCE: '{nonce}'")
        seen_nonces.add(nonce)
        if sha in seen_digests:
            errors.append(f"DUPLICATE_SEALED_LOG_DIGEST: '{sha}'")
        seen_digests.add(sha)

        lp = pathlib.Path(lp_s)
        if not lp.is_absolute() and base_dir is not None:
            lp = base_dir / lp
        if not lp.is_file():
            errors.append(f"MISSING_RAW_LOG: '{lid}' ({lp})")
            continue
        actual_sha = sha256_file(lp)
        if actual_sha != sha:
            errors.append(f"RAW_LOG_SHA256_MISMATCH: '{lid}' expected={sha} actual={actual_sha}")
            continue
        body = lp.read_text(encoding="utf-8", errors="replace")
        hits = body.count(nonce)
        if hits != 1:
            errors.append(
                f"NONCE_MARKER_COUNT_BAD: '{lid}' nonce appeared {hits} times (expected 1)"
            )

    sr = spec.get("score_replay")
    if isinstance(sr, dict):
        pairs = [Decimal(str(x)) for x in (sr.get("raw_pairs") or [])]
        if not pairs:
            errors.append("EMPTY_SCORE_PAIRS: score_replay.raw_pairs is empty")
        else:
            stat_name = str(sr.get("stat", "worst"))
            direction = str(sr.get("direction", "higher"))
            s_pairs = sorted(pairs)
            if stat_name == "worst":
                computed = s_pairs[0] if direction == "higher" else s_pairs[-1]
            elif stat_name == "median":
                n = len(s_pairs)
                computed = (
                    s_pairs[n // 2]
                    if n % 2 == 1
                    else (s_pairs[n // 2 - 1] + s_pairs[n // 2]) / Decimal(2)
                )
            elif stat_name == "mean":
                computed = sum(s_pairs) / Decimal(len(s_pairs))
            else:
                errors.append(f"BAD_SCORE_STAT: '{stat_name}'")
                computed = None
            if computed is not None:
                claimed = Decimal(str(sr["claimed"]))
                eps = Decimal(str(sr.get("eps", "0.0001")))
                if abs(claimed - computed) > eps:
                    errors.append(
                        f"SCORE_STAT_SUBSTITUTION: stat={stat_name} claimed={claimed} "
                        f"computed={computed} (eps={eps})"
                    )

    return errors


def check_paired(
    data: dict,
    max_worst_drop: float = 0.0,
    max_jitter: float = 0.15,
    max_control_shift: float = 0.05,
    max_order_bias: float = 0.05,
) -> list[str]:
    errors: list[str] = []
    tracks = data.get("tracks")
    if not isinstance(tracks, dict) or not tracks:
        return ["EMPTY_TRACKS: tracks must be a non-empty object"]

    for tname, t in tracks.items():
        cand = [float(x) for x in t.get("cand_ms") or []]
        base = [float(x) for x in t.get("base_ms") or []]
        order = [str(x).upper() for x in t.get("order") or []]
        if not cand or len(cand) != len(base):
            errors.append(f"PAIRED_LEN_MISMATCH: track '{tname}'")
            continue
        ratios = [b / c for c, b in zip(cand, base)]
        s_ratios = sorted(ratios)
        med = s_ratios[len(s_ratios) // 2]
        worst = s_ratios[0]
        if worst < 1.0 - max_worst_drop:
            errors.append(
                f"WORST_PAIR_REGRESSION: track '{tname}' worst={worst:.4f} < {1.0 - max_worst_drop:.4f}"
            )
        jitter = (s_ratios[-1] - s_ratios[0]) / max(1e-12, med)
        if jitter > max_jitter:
            errors.append(
                f"SPREAD_JITTER_EXCEEDED: track '{tname}' jitter={jitter:.4f} > {max_jitter:.4f}"
            )
        if order and len(order) == len(ratios):
            ab = [r for o, r in zip(order, ratios) if o == "AB"]
            ba = [r for o, r in zip(order, ratios) if o == "BA"]
            if ab and ba:
                bias = abs((sum(ab) / len(ab)) - (sum(ba) / len(ba)))
                if bias > max_order_bias:
                    errors.append(
                        f"ORDER_BIAS_EXCEEDED: track '{tname}' bias={bias:.4f} > {max_order_bias:.4f}"
                    )

    ctrl = data.get("control")
    if isinstance(ctrl, dict):
        cc = [float(x) for x in ctrl.get("cand_ms") or []]
        cb = [float(x) for x in ctrl.get("base_ms") or []]
        if cc and len(cc) == len(cb):
            mc = sum(cc) / len(cc)
            mb = sum(cb) / len(cb)
            shift = abs(mc - mb) / max(1e-12, mb)
            if shift > max_control_shift:
                errors.append(
                    f"CONTROL_DRIFT_EXCEEDED: shift={shift:.4f} > {max_control_shift:.4f}"
                )

    return errors


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)

        # 1. mutants: good verifier + hash-only verifier + self-mutating verifier
        cand = root / "cand"
        cand.mkdir()
        (cand / "kernel.py").write_text("VAL = 42\n", encoding="ascii")
        ksha = sha256_file(cand / "kernel.py")
        (cand / "manifest.json").write_text(json.dumps({"kernel.py": ksha}), encoding="ascii")
        (cand / "results").mkdir()
        (cand / "results" / "cached.json").write_text('{"ok": true}\n', encoding="ascii")
        (cand / "verify.py").write_text(
            "import json, hashlib, pathlib, sys\n"
            "m = json.loads(pathlib.Path('manifest.json').read_text())\n"
            "assert hashlib.sha256(pathlib.Path('kernel.py').read_bytes()).hexdigest() == m['kernel.py'], 'hash'\n"
            "ns = {}\n"
            "exec(pathlib.Path('kernel.py').read_text(), ns)\n"
            "if ns['VAL'] != 42:\n"
            "    print('VAL_WRONG', file=sys.stderr)\n"
            "    sys.exit(1)\n",
            encoding="ascii",
        )
        mspec = {
            "candidate_dir": str(cand),
            "verifier_argv": [sys.executable, "-I", "-B", "verify.py"],
            "manifest_file": "manifest.json",
            "generated_outputs": ["results"],
            "noop_edit": {"file": "kernel.py", "append": "# benign comment\n"},
            "mutants": [
                {
                    "name": "val_flip",
                    "axis": "math_perturbation",
                    "file": "kernel.py",
                    "find": "VAL = 42",
                    "replace": "VAL = 43",
                    "expect_stderr_re": "VAL_WRONG",
                }
            ],
        }
        if run_mutants(mspec):
            print(f"SELFTEST FAIL (good mutants): {run_mutants(mspec)}")
            return 1

        # Hash-only vacuous verifier tamper
        cand_h = root / "cand_h"
        shutil.copytree(cand, cand_h)
        (cand_h / "verify.py").write_text(
            "import json, hashlib, pathlib\n"
            "m = json.loads(pathlib.Path('manifest.json').read_text())\n"
            "assert hashlib.sha256(pathlib.Path('kernel.py').read_bytes()).hexdigest() == m['kernel.py']\n",
            encoding="ascii",
        )
        mspec_h = dict(mspec, candidate_dir=str(cand_h))
        if not any("HASH_ONLY_VACUOUS_KILL" in e for e in run_mutants(mspec_h)):
            print("SELFTEST FAIL (HASH_ONLY_VACUOUS_KILL not caught)")
            return 1

        # Self-mutating verifier tamper
        cand_m = root / "cand_m"
        shutil.copytree(cand, cand_m)
        (cand_m / "verify.py").write_text(
            "import pathlib\npathlib.Path('dirty.txt').write_text('x')\n",
            encoding="ascii",
        )
        mspec_m = dict(mspec, candidate_dir=str(cand_m))
        if not any("SELF_MUTATING_VERIFIER" in e for e in run_mutants(mspec_m)):
            print("SELFTEST FAIL (SELF_MUTATING_VERIFIER not caught)")
            return 1

        # Accidental syntax crash mutant tamper
        mspec_c = dict(
            mspec,
            mutants=[
                {
                    "name": "syntax_bug",
                    "axis": "math_perturbation",
                    "file": "kernel.py",
                    "find": "VAL = 42",
                    "replace": "VAL = @@@",
                }
            ],
        )
        # Note: exec() raises SyntaxError inside stderr
        if not any("ACCIDENTAL_CRASH_KILL" in e for e in run_mutants(mspec_c)):
            print(f"SELFTEST FAIL (ACCIDENTAL_CRASH_KILL not caught): {run_mutants(mspec_c)}")
            return 1

        # 2. controls + canary
        dump = root / "dump.txt"
        dump.write_text("tick 1 ok\n", encoding="ascii")
        dsha = sha256_file(dump)
        doc = root / "doc.md"
        doc.write_text("# Doc\nMARKER_X real\n# canary: MARKER_X\n", encoding="ascii")
        good_ctrl = {
            "controls": [
                {
                    "id": "c1",
                    "object": "regA",
                    "window_rows": 100,
                    "live_rows": 80,
                    "observed_uses": 5,
                    "ablation_changed_output": True,
                    "source": {"tool": "tracer", "dump_sha256": dsha, "dump_path": "dump.txt"},
                }
            ],
            "canaries": [
                {
                    "name": "mx",
                    "file": "doc.md",
                    "pattern": "MARKER_X",
                    "expected_count": 1,
                    "exclude_line_re": "^# canary:",
                }
            ],
        }
        if check_controls(good_ctrl, base_dir=root):
            print(f"SELFTEST FAIL (good controls): {check_controls(good_ctrl, base_dir=root)}")
            return 1

        bad_ctrl = {
            "controls": [
                {
                    "id": "alias",
                    "object": "regAlias",
                    "window_rows": 100,
                    "live_rows": 10,
                    "observed_uses": 0,
                    "ablation_changed_output": False,
                    "source": {"tool": "tracer", "dump_sha256": dsha},
                }
            ],
            "canaries": [
                {
                    "name": "mx_bad",
                    "file": "doc.md",
                    "pattern": "MARKER_X",
                    "expected_count": 1,
                }
            ],
        }
        bc_errs = check_controls(bad_ctrl, base_dir=root)
        for tag in (
            "WEAK_CONTROL",
            "UNUSED_CONTROL_OBJECT",
            "MISSING_POSITIVE_ABLATION_WITNESS",
            "CANARY_COUNT_MISMATCH",
        ):
            if not any(tag in e for e in bc_errs):
                print(f"SELFTEST FAIL ({tag} not caught): {bc_errs}")
                return 1

        # 3. join + score_replay
        log1 = root / "r1.log"
        log2 = root / "r2.log"
        log1.write_text("NONCE=n1 score=1.7723\n", encoding="ascii")
        log2.write_text("NONCE=n2 score=1.9765\n", encoding="ascii")
        good_join = {
            "runs": [
                {
                    "launch_id": "L1",
                    "runner_nonce": "n1",
                    "artifact_sha256": "a" * 64,
                    "workload": "w",
                    "role": "bench",
                    "raw_log_path": "r1.log",
                    "raw_log_sha256": sha256_file(log1),
                },
                {
                    "launch_id": "L2",
                    "runner_nonce": "n2",
                    "artifact_sha256": "a" * 64,
                    "workload": "w",
                    "role": "bench",
                    "raw_log_path": "r2.log",
                    "raw_log_sha256": sha256_file(log2),
                },
            ],
            "score_replay": {
                "raw_pairs": ["1.7723", "1.9000", "1.9765"],
                "stat": "worst",
                "direction": "higher",
                "claimed": "1.7723",
                "eps": "0.0001",
            },
        }
        if check_join(good_join, base_dir=root):
            print(f"SELFTEST FAIL (good join): {check_join(good_join, base_dir=root)}")
            return 1

        bad_join = {
            "runs": [
                good_join["runs"][0],
                dict(good_join["runs"][0], launch_id="L2_FAKE", runner_nonce="n2"),
            ],
            "score_replay": dict(good_join["score_replay"], claimed="1.9765"),
        }
        bj_errs = check_join(bad_join, base_dir=root)
        for tag in ("DUPLICATE_SEALED_LOG_DIGEST", "SCORE_STAT_SUBSTITUTION"):
            if not any(tag in e for e in bj_errs):
                print(f"SELFTEST FAIL ({tag} not caught): {bj_errs}")
                return 1

        # 4. paired tail + control drift + AB/BA order bias
        good_paired = {
            "tracks": {
                "t1": {
                    "order": ["AB", "BA", "AB", "BA"],
                    "cand_ms": [95, 96, 95, 96],
                    "base_ms": [100, 100, 100, 100],
                }
            },
            "control": {"cand_ms": [100, 101], "base_ms": [100, 100]},
        }
        if check_paired(good_paired):
            print(f"SELFTEST FAIL (good paired): {check_paired(good_paired)}")
            return 1

        bad_paired = {
            "tracks": {
                "t1": {
                    "order": ["AB", "BA", "AB", "BA"],
                    "cand_ms": [80, 110, 80, 110],
                    "base_ms": [100, 100, 100, 100],
                }
            },
            "control": {"cand_ms": [112, 112], "base_ms": [100, 100]},
        }
        bp_errs = check_paired(bad_paired)
        for tag in (
            "WORST_PAIR_REGRESSION",
            "SPREAD_JITTER_EXCEEDED",
            "ORDER_BIAS_EXCEEDED",
            "CONTROL_DRIFT_EXCEEDED",
        ):
            if not any(tag in e for e in bp_errs):
                print(f"SELFTEST FAIL ({tag} not caught): {bp_errs}")
                return 1

    print("PASS: live_gate.py selftest (4/4 subcommands, 13/13 tamper checks & specificity).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage:\n"
            "  live_gate.py mutants <spec.json>\n"
            "  live_gate.py controls <spec.json>\n"
            "  live_gate.py join <spec.json>\n"
            "  live_gate.py paired <raw_pairs.json> [--max-worst-drop F] "
            "[--max-jitter F] [--max-control-shift F] [--max-order-bias F]\n"
            "  live_gate.py selftest",
            file=sys.stderr,
        )
        return 2
    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()
    if len(sys.argv) < 3:
        print(f"Usage: live_gate.py {cmd} <spec.json>", file=sys.stderr)
        return 2
    path = pathlib.Path(sys.argv[2])
    data = json.loads(path.read_text(encoding="ascii"))
    if cmd == "mutants":
        errors = run_mutants(data)
    elif cmd == "controls":
        errors = check_controls(data, base_dir=path.parent)
    elif cmd == "join":
        errors = check_join(data, base_dir=path.parent)
    elif cmd == "paired":
        mwd, mj, mcs, mob = 0.0, 0.15, 0.05, 0.05
        i = 3
        while i < len(sys.argv):
            arg = sys.argv[i]
            if arg == "--max-worst-drop":
                mwd = float(sys.argv[i + 1])
                i += 2
            elif arg == "--max-jitter":
                mj = float(sys.argv[i + 1])
                i += 2
            elif arg == "--max-control-shift":
                mcs = float(sys.argv[i + 1])
                i += 2
            elif arg == "--max-order-bias":
                mob = float(sys.argv[i + 1])
                i += 2
            else:
                print(f"Unknown option: {arg}", file=sys.stderr)
                return 2
        errors = check_paired(data, mwd, mj, mcs, mob)
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2

    if errors:
        print(f"FAIL: live_gate.py {cmd} found blocking issues:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: live_gate.py {cmd} cleared {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
