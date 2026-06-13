
# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Any, Sequence
try:
    from .runner import run_facility_leasing_agent
except Exception:
    from runner import run_facility_leasing_agent  # type: ignore

def run_universe(targets: Sequence[dict[str, Any]], *, field: str = "반도체") -> list[dict[str, Any]]:
    rows=[]
    for t in targets:
        try:
            packet=run_facility_leasing_agent(company_dir=t.get('company_dir') or t.get('slug') or t.get('company'), company=t.get('company') or t.get('name'), stock_code=t.get('stock_code') or t.get('ticker') or '', field=field)
            rows.append({'company': packet.get('company'), 'status': packet.get('status'), 'domain_label': packet.get('domain_label'), 'domain_signal': packet.get('domain_signal')})
        except Exception as e:
            rows.append({'company': t.get('company') or t.get('name'), 'status': 'ERROR', 'error': str(e)})
    return rows
