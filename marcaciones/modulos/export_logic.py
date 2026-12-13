# export_logic.py
from __future__ import annotations

import pandas as pd
from datetime import timedelta
from helpers import is_dash_out, series_time_since_midnight, _time_to_td

def build_events(df_r: pd.DataFrame, dates_to_process, hora_tope_time):
    """
    Implementa export de eventos, devolviendo df_events:
      columnas: ID_KEY, MOVIMIENTO_DT (datetime), FECHA_LOGICA (date)
      
    FECHA_LOGICA es la fecha del DÍA al que pertenece la marcación,
    considerando que marcaciones de madrugada (≤05:00) pertenecen al día ANTERIOR.
    """
    events = []
    hora_tope_td = _time_to_td(hora_tope_time)

    df_r = df_r.copy()
    df_r["_IS_DASH"] = df_r["OUT_RAW"].map(is_dash_out)

    df_in_all = df_r[df_r["IN_DT"].notna()].copy()
    if not df_in_all.empty:
        in_td_all = series_time_since_midnight(df_in_all["IN_DT"])
        df_in_all["_IN_MADRUGADA"] = in_td_all <= hora_tope_td
    else:
        df_in_all["_IN_MADRUGADA"] = False

    had_in_by_day = {}
    tmp_in = df_r[df_r["IN_DT"].notna()].copy()
    if not tmp_in.empty:
        for d in sorted(tmp_in["IN_DATE"].dropna().unique()):
            had_in_by_day[d] = set(tmp_in.loc[tmp_in["IN_DATE"] == d, "ID_KEY"].dropna().astype(str).unique())

    def ids_with_late_out_same_day(d):
        tmp = df_r[
            (df_r["OUT_DT"].notna()) &
            (~df_r["OUT_RAW"].map(is_dash_out)) &
            (df_r["OUT_DATE"] == d)
        ].copy()
        if tmp.empty:
            return set()
        out_td = series_time_since_midnight(tmp["OUT_DT"])
        return set(tmp.loc[out_td > hora_tope_td, "ID_KEY"].dropna().astype(str).unique())

    def ids_with_any_out_same_day(d):
        tmp = df_r[
            (df_r["OUT_DT"].notna()) &
            (~df_r["OUT_RAW"].map(is_dash_out)) &
            (df_r["OUT_DATE"] == d)
        ]
        if tmp.empty:
            return set()
        return set(tmp["ID_KEY"].dropna().astype(str).unique())

    for d in dates_to_process:
        d_prev = d - timedelta(days=1)
        d_next = d + timedelta(days=1)

        had_in_prev = had_in_by_day.get(d_prev, set())
        ids_late_out_d = ids_with_late_out_same_day(d)

        df_in_d = df_r[df_r["IN_DATE"] == d].copy()
        valid_in_ids = set()

        if not df_in_d.empty:
            in_td = series_time_since_midnight(df_in_d["IN_DT"])
            df_in_d["_IN_MADRUGADA"] = in_td <= hora_tope_td

            mask_discard = (
                df_in_d["ID_KEY"].astype(str).isin(had_in_prev) &
                df_in_d["_IN_MADRUGADA"] &
                (~df_in_d["ID_KEY"].astype(str).isin(ids_late_out_d))
            )
            df_in_d = df_in_d[~mask_discard].copy()

            if not df_in_d.empty:
                min_in_d = (
                    df_in_d.groupby(["ID_KEY"], dropna=False)["IN_DT"]
                    .min()
                    .reset_index()
                    .rename(columns={"IN_DT": "MOVIMIENTO_DT"})
                )
                # ✅ CORRECCIÓN: Agregar fecha lógica (día D para entradas)
                min_in_d["FECHA_LOGICA"] = d
                events.append(min_in_d)
                valid_in_ids = set(min_in_d["ID_KEY"].dropna().astype(str).unique())

        if not valid_in_ids:
            continue

        # Verificar si la ÚLTIMA entrada del día tiene salida válida
        valid_in_ids_for_out = set()
        df_day = df_r[df_r["IN_DATE"] == d].copy()
        
        for id_key in valid_in_ids:
            id_rows = df_day[df_day["ID_KEY"].astype(str) == id_key]
            if id_rows.empty:
                continue
            # Si la última entrada (por hora) NO tiene "-" → puede tener salida
            if not is_dash_out(id_rows.sort_values("IN_DT").iloc[-1]["OUT_RAW"]):
                valid_in_ids_for_out.add(id_key)
        
        if not valid_in_ids_for_out:
            continue

        df_out_cand = df_r[
            (df_r["IN_DATE"] == d) &
            (df_r["OUT_DT"].notna()) &
            (~df_r["OUT_RAW"].map(is_dash_out)) &
            (df_r["ID_KEY"].astype(str).isin(valid_in_ids_for_out))
        ].copy()

        if not df_out_cand.empty:
            out_td = series_time_since_midnight(df_out_cand["OUT_DT"])
            mask_out = (df_out_cand["OUT_DATE"] == d) | ((df_out_cand["OUT_DATE"] == d_next) & (out_td <= hora_tope_td))
            df_out_cand = df_out_cand[mask_out].copy()

        df_rescue = df_r[
            (df_r["IN_DATE"] == d_next) &
            (df_r["OUT_DT"].notna()) &
            (~df_r["OUT_RAW"].map(is_dash_out))
        ].copy()

        if not df_rescue.empty:
            df_rescue = df_rescue.merge(
                df_in_all[["ID_KEY", "IN_DT", "_IN_MADRUGADA"]],
                on=["ID_KEY", "IN_DT"],
                how="left"
            )
            df_rescue["_IN_MADRUGADA"] = df_rescue["_IN_MADRUGADA"].fillna(False)

            out_td2 = series_time_since_midnight(df_rescue["OUT_DT"])
            df_rescue["_OUT_MADRUGADA"] = out_td2 <= hora_tope_td

            ids_out_same_day_d = ids_with_any_out_same_day(d)

            df_rescue = df_rescue[
                (df_rescue["_IN_MADRUGADA"]) &
                (df_rescue["ID_KEY"].astype(str).isin(valid_in_ids_for_out)) &
                (df_rescue["OUT_DATE"] == d_next) &
                (df_rescue["_OUT_MADRUGADA"]) &
                (~df_rescue["ID_KEY"].astype(str).isin(ids_out_same_day_d))
            ].copy()

            if not df_rescue.empty:
                df_out_cand = pd.concat([df_out_cand, df_rescue], ignore_index=True)

        if df_out_cand.empty:
            continue

        max_out_d = (
            df_out_cand.groupby(["ID_KEY"], dropna=False)["OUT_DT"]
            .max()
            .reset_index()
            .rename(columns={"OUT_DT": "MOVIMIENTO_DT"})
        )
        # ✅ CORRECCIÓN: Salidas pertenecen al día D (aunque el timestamp sea D+1 en madrugada)
        max_out_d["FECHA_LOGICA"] = d
        events.append(max_out_d)

    if not events:
        raise ValueError("No se generaron eventos para exportar (revisa datos).")

    df_events = pd.concat(events, ignore_index=True)
    df_events = df_events.drop_duplicates(subset=["ID_KEY", "MOVIMIENTO_DT"]).copy()
    df_events = df_events.sort_values(["ID_KEY", "MOVIMIENTO_DT"]).reset_index(drop=True)
    return df_events
