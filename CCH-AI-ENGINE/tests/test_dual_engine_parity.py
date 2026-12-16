"""Live Dual-Engine Parity Verification for CCH-AI-ENGINE (MySQL vs PostgreSQL 14.5)."""

from app.core.config import settings
from app.core.db_adapter import get_db_connection, get_db_info
from app.services.cch_backend_client import backend_client
from app.services.core_service import core_service
from app.services.analytics_service import analytics_service


def run_suite(driver: str) -> None:
    settings.DB_DRIVER = driver
    info = get_db_info()
    print(f"\n=== TESTING CCH-AI-ENGINE WITH DB_DRIVER={info['driver']} (db={info['database']}) ===")

    # 1. Track active WhatsApp ticket
    t1 = backend_client.track_shipment("POS12081448WA")
    assert t1 and t1.get("ticket_id") == "40005CC2026120821482249", f"track_shipment failed: {t1}"
    print(f"  [1/5] track_shipment(POS12081448WA) -> ticket={t1['ticket_id']}, type={t1['type']} OK")

    # 2. Track X-Ray shipment
    t2 = backend_client.track_shipment("P2201040023584")
    assert t2 is not None, "track_shipment(X-Ray) returned None"
    print(f"  [2/5] track_shipment(P2201040023584) -> type={t2['type']} OK")

    # 3. Core global search
    sr = core_service.search_complaints("POS12081448WA", limit=5)
    assert isinstance(sr, list) and len(sr) >= 1, f"search_complaints failed: {sr}"
    print(f"  [3/5] core_service.search_complaints -> hits={len(sr)}, first={sr[0].get('id') or sr[0].get('ticket_id')} OK")

    # 4. Sentiment analytics aggregation
    an = analytics_service.get_sentiment_analytics()
    total = an.get("summary", {}).get("total_tickets") or an.get("total_tickets")
    assert total and int(total) >= 7000, f"analytics failed: {list(an.keys())}"
    print(f"  [4/5] analytics_service.get_sentiment_analytics -> total_tickets={total} OK")

    # 5. Transactional IDENTITY insert + lastrowid test (rolled back cleanly!)
    conn = get_db_connection(driver)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO cchentricus (Nama_Lengkap, Email, Nomor_HP, Alamat, Kantor_Tambah, Ditambah_Oleh) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        ("Test Parity", "test@pos.local", "WA:628000000000", "Bandung", "40005", "PARITY_TEST"),
    )
    new_id = cur.lastrowid
    conn.rollback()
    cur.close()
    conn.close()
    assert new_id and int(new_id) > 0, f"cursor.lastrowid failed on {driver}: {new_id}"
    print(f"  [5/5] INSERT cchentricus lastrowid={new_id} (rolled back cleanly) OK")


if __name__ == "__main__":
    run_suite("mysql")
    run_suite("postgres")
    print("\nALL 10/10 DUAL-ENGINE AI VERIFICATION CHECKS PASSED!")

