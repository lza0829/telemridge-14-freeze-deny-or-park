from __future__ import annotations
import sqlite3
from app.services.common import now

# 冻结去向两档：与“冻结是否”正交的独立切换，两档对同一笔去向互斥。
FREEZE_DEST_REJECT = "一律拒收"
FREEZE_DEST_PARK = "旁路停放"
FREEZE_DEST_VALUES = (FREEZE_DEST_REJECT, FREEZE_DEST_PARK)

_FREEZE_DEST_ALIASES = {
    FREEZE_DEST_REJECT: FREEZE_DEST_REJECT,
    "拒收": FREEZE_DEST_REJECT,
    "拒绝": FREEZE_DEST_REJECT,
    "硬拒": FREEZE_DEST_REJECT,
    "reject": FREEZE_DEST_REJECT,
    "refuse": FREEZE_DEST_REJECT,
    "deny": FREEZE_DEST_REJECT,
    "drop": FREEZE_DEST_REJECT,
    FREEZE_DEST_PARK: FREEZE_DEST_PARK,
    "停放": FREEZE_DEST_PARK,
    "旁路": FREEZE_DEST_PARK,
    "旁路停放态": FREEZE_DEST_PARK,
    "park": FREEZE_DEST_PARK,
    "parked": FREEZE_DEST_PARK,
    "parking": FREEZE_DEST_PARK,
    "bypass": FREEZE_DEST_PARK,
    "hold": FREEZE_DEST_PARK,
}

_FROZEN_ALIASES = {
    "是": "是",
    "否": "否",
    "true": "是",
    "1": "是",
    "yes": "是",
    "on": "是",
    "开": "是",
    "false": "否",
    "0": "否",
    "no": "否",
    "off": "否",
    "关": "否",
}


def normalize_freeze_dest(value: str | None, default: str = FREEZE_DEST_REJECT) -> str:
    if value is None:
        return default
    try:
        return parse_freeze_dest(value)
    except ValueError:
        return default


def parse_freeze_dest(value: str) -> str:
    """把页面/API 传入的去向文案归一到两档 canonical；无法识别则报错。"""
    key = str(value).strip()
    if key in FREEZE_DEST_VALUES:
        return key
    mapped = _FREEZE_DEST_ALIASES.get(key.lower())
    if mapped is not None:
        return mapped
    raise ValueError(f"冻结去向无效：{value}（只允许 {FREEZE_DEST_REJECT} / {FREEZE_DEST_PARK}）")


def normalize_frozen(value: str | None, default: str = "否") -> str:
    if value is None:
        return default
    key = str(value).strip()
    return _FROZEN_ALIASES.get(key.lower() if key else key, key if key in ("是", "否") else default)


def policy_freeze_dest(pol: sqlite3.Row) -> str:
    data = dict(pol)
    return normalize_freeze_dest(data.get("freeze_dest"), FREEZE_DEST_REJECT)


def get_policy(conn: sqlite3.Connection) -> sqlite3.Row:
    return conn.execute("SELECT * FROM policy WHERE id=1").fetchone()


def active_depth(conn: sqlite3.Connection) -> int:
    """在缓深度：只数普通在缓/待补；旁路停放不计入。"""
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM buffer_rows WHERE status IN ('在缓','待补')"
    ).fetchone()
    return int(row["c"] or 0)


def parked_count(conn: sqlite3.Connection) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM buffer_rows WHERE status='停放'"
    ).fetchone()
    return int(row["c"] or 0)


def next_seq(conn: sqlite3.Connection, device_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(seq),0) AS m FROM buffer_rows WHERE device_id=?",
        (device_id,),
    ).fetchone()
    return int(row["m"] or 0) + 1


def add_event(conn: sqlite3.Connection, device_id: int | None, kind: str, detail: str) -> None:
    conn.execute(
        "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
        (device_id, kind, detail, now()),
    )


def transfer_parked_on_unfreeze(conn: sqlite3.Connection) -> list[dict]:
    """解冻后把全部旁路停放笔转入普通在缓；逐笔留第二道可核变化。

    停放态在解冻前不占在缓深度、不被回执核消化；这里是唯一的转入关口，
    转入后才走普通在缓 -> 回执消化路径。
    """
    rows = conn.execute(
        "SELECT * FROM buffer_rows WHERE status='停放' ORDER BY id"
    ).fetchall()
    transferred: list[dict] = []
    for r in rows:
        conn.execute(
            "UPDATE buffer_rows SET status='在缓' WHERE id=? AND status='停放'",
            (r["id"],),
        )
        add_event(
            conn,
            int(r["device_id"]),
            "解冻转入",
            f"停放→在缓|id={r['id']}|seq={r['seq']}|载荷={r['payload']}",
        )
        transferred.append(dict(r))
    return transferred


def refresh_verify(conn: sqlite3.Connection) -> None:
    pol = get_policy(conn)
    depth = active_depth(conn)
    parked = parked_count(conn)
    online = conn.execute("SELECT COUNT(*) AS c FROM devices WHERE online='是'").fetchone()["c"]
    pending = conn.execute("SELECT COALESCE(SUM(pending),0) AS c FROM disconnects").fetchone()["c"]
    acked = conn.execute("SELECT COUNT(*) AS c FROM acks").fetchone()["c"]
    proj = (
        f"深度={depth}/{pol['buffer_cap']};软={pol['soft_water']};硬={pol['hard_water']};"
        f"背压={pol['backpressure']};稀样每{pol['downsample_n']}条;"
        f"在线端={online};断线积压={pending};回执数={acked};"
        f"冻结={pol['frozen']};冻结去向={policy_freeze_dest(pol)};旁路停放={parked}"
    )
    conn.execute("DELETE FROM verify_proj")
    conn.execute(
        "INSERT INTO verify_proj(kind, projection, at) VALUES (?,?,?)",
        ("综合", proj, now()),
    )


def should_downsample(conn: sqlite3.Connection, device_id: int, seq: int) -> bool:
    pol = get_policy(conn)
    n = max(1, int(pol["downsample_n"]))
    if pol["backpressure"] != "降采样":
        return False
    return seq % n != 1


def admit_sample(conn: sqlite3.Connection, device_id: int, payload: str) -> dict:
    pol = get_policy(conn)

    # 冻结闸门最优先：冻结期间的去向只由“冻结是否 + 冻结去向”两档裁决，
    # 绝不借用硬水位拒收、离线待补、软位阻挡、稀样或半缓等其它路径。
    if normalize_frozen(pol["frozen"]) == "是":
        dest = policy_freeze_dest(pol)
        seq = next_seq(conn, device_id)

        if dest == FREEZE_DEST_REJECT:
            # 一律拒收：本笔失败；不新增在缓/待补，深度不升，不留任何停放占位。
            add_event(
                conn,
                device_id,
                "冻结拒收",
                f"seq={seq}|载荷={payload}|去向={dest}",
            )
            refresh_verify(conn)
            return {
                "ok": False,
                "reason": f"冻结中：冻结去向为「{dest}」，本笔一律拒收，未入缓冲、无停放痕迹",
                "status": "拒收",
                "dest": dest,
                "freeze_dest": dest,
                "parked": False,
                "seq": seq,
                "depth": active_depth(conn),
                "parked_count": parked_count(conn),
            }

        # 旁路停放：进入可核的停放态（buffer_rows.status='停放'），
        # 不计在缓深度；解冻前回执核不得点名消化；解冻时统一转入在缓。
        cur = conn.execute(
            "INSERT INTO buffer_rows(device_id, seq, payload, status, at) "
            "VALUES (?,?,?, '停放', ?)",
            (device_id, seq, payload, now()),
        )
        park_id = int(cur.lastrowid)
        add_event(
            conn,
            device_id,
            "冻结停放",
            f"停放痕迹#{park_id}|seq={seq}|载荷={payload}|去向={dest}",
        )
        refresh_verify(conn)
        return {
            "ok": True,
            "reason": "冻结中：已进入旁路停放态；不计入在缓深度，解冻转入在缓后方可被回执消化",
            "status": "停放",
            "dest": dest,
            "freeze_dest": dest,
            "parked": True,
            "id": park_id,
            "seq": seq,
            "trace": f"停放痕迹#{park_id}|端{device_id}|seq={seq}|载荷={payload}",
            "depth": active_depth(conn),
            "parked_count": parked_count(conn),
        }

    depth = active_depth(conn)
    seq = next_seq(conn, device_id)
    disc = conn.execute(
        "SELECT since FROM disconnects WHERE device_id=?", (device_id,)
    ).fetchone()
    offline = disc and disc["since"]

    if depth >= int(pol["hard_water"]):
        mode = pol["backpressure"]
        if mode == "丢弃":
            add_event(conn, device_id, "背压丢弃", f"seq={seq}|depth={depth}")
            refresh_verify(conn)
            return {"ok": False, "reason": "硬水位丢弃", "status": "丢弃", "seq": seq}
        if mode == "降采样" and should_downsample(conn, device_id, seq):
            add_event(conn, device_id, "稀样跳过", f"seq={seq}")
            refresh_verify(conn)
            return {"ok": False, "reason": "稀样跳过", "status": "稀样", "seq": seq}
        if mode == "拒收":
            add_event(conn, device_id, "背压拒收", f"seq={seq}|depth={depth}")
            refresh_verify(conn)
            return {"ok": False, "reason": "硬水位拒收", "status": "拒收", "seq": seq}

    status = "待补" if offline else "在缓"
    conn.execute(
        "INSERT INTO buffer_rows(device_id, seq, payload, status, at) VALUES (?,?,?,?,?)",
        (device_id, seq, payload, status, now()),
    )
    if offline:
        conn.execute(
            "UPDATE disconnects SET pending=pending+1 WHERE device_id=?",
            (device_id,),
        )
    add_event(conn, device_id, "入缓", f"seq={seq}|{status}")
    refresh_verify(conn)
    return {"ok": True, "reason": "已入缓", "status": status, "seq": seq, "depth": active_depth(conn)}
