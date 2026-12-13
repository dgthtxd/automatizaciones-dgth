import os
import pyodbc
import pandas as pd

server = "vtgho42nwfoe7ea7jzf4qrtrte-ook37fvegl3ejhtckveoccyhaq.datawarehouse.fabric.microsoft.com"
database = "gld_dgth_wh"

username = "dgth.txd@pucp.edu.pe"
password = "7-e$bIa5^$IE1mpkCysq"

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password};"
    "Authentication=ActiveDirectoryPassword;"
    "Encrypt=yes;"
)

query = """
WITH posiciones_reporte AS (
    -- 1. Obtenemos las posiciones y fechas aplicando las condiciones unificadas de fecha y grupo de pago
    SELECT 
        a.posicion,
        p.fecha
    FROM reporte_presupuestal_h AS p
    INNER JOIN personal_activos_corte_h AS a
        ON p.id_reg_fecha = a.id_reg_fecha
    WHERE a.posicion IS NOT NULL
        AND a.grupo_pago <> 'GP_JUB'
        AND a.descripcion_unidad_de_negocio <> 'Personal Docente'
        AND p.tipo_de_ejecucion = 'TE_NOM'
        AND (
            -- Condición 1: Personal no practicante desde octubre 2025
            (a.grupo_pago <> 'GP_PRACT' AND p.fecha >= '2025-10-01')
            OR
            -- Condición 2: Practicantes desde enero 2025
            (a.grupo_pago = 'GP_PRACT' AND p.fecha >= '2025-01-01')
        )
),
posiciones_directas AS (
    -- 2. Obtenemos las posiciones y fechas directamente de personal_activos
    SELECT 
        posicion,
        fecha
    FROM personal_activos
    WHERE posicion IS NOT NULL
        AND grupo_pago <> 'GP_JUB'
        AND descripcion_unidad_de_negocio <> 'Personal Docente'
),
posiciones_consolidadas AS (
    -- 3. Juntamos ambos orígenes de datos
    SELECT posicion, fecha FROM posiciones_reporte
    UNION
    SELECT posicion, fecha FROM posiciones_directas
),
posiciones_maximas AS (
    -- 4. Calculamos la fecha máxima para cada posición única
    SELECT 
        posicion,
        MAX(fecha) AS max_fecha
    FROM posiciones_consolidadas
    GROUP BY 
        posicion
),
posiciones_con_fecha_efectiva AS (
    -- 5. Buscamos la fecha exacta o inmediatamente inferior disponible en la vista para esa posición
    SELECT 
        m.posicion,
        m.max_fecha,
        MAX(v.fecha) AS fecha_efectiva_vista
    FROM posiciones_maximas m
    LEFT JOIN vw_personal_activos_h v
        ON m.posicion = v.posicion
       AND v.fecha <= m.max_fecha
    GROUP BY 
        m.posicion, 
        m.max_fecha
),
bajas_unicas AS (
    -- 6. Pre-procesamos personal_baja_h para obtener la MÁXIMA fecha_efectiva por cada combinación de clave
    SELECT 
        id_reg,
        id_puesto,
        unidad_organiz,
        descripcion_motivo,
        fecha_efectiva
    FROM (
        SELECT 
            id_reg,
            id_puesto,
            unidad_organiz,
            descripcion_motivo,
            fecha_efectiva,
            ROW_NUMBER() OVER (
                PARTITION BY id_reg, id_puesto, unidad_organiz 
                ORDER BY fecha_efectiva DESC
            ) AS rn
        FROM personal_baja_h
    ) b_ranked
    WHERE rn = 1
)
-- 7. Consulta principal con LEFT JOIN a la vista y a las bajas deducidas
SELECT 
    CONCAT(v.id_empleado, '-', v.reg_empleado, '-', pf.posicion)        AS Name,
    v.fecha                                           AS Fecha,
    v.id_empleado                                     AS Id_PUCP,
    v.apellidos_y_nombres                             AS Apellidos_y_Nombres,
    v.apellido_1                                       AS Primer_Apellido,
    v.apellido_2                                       AS Segundo_Apellido,
    v.nombre_1                                        AS Primer_Nombre,
    v.nombre_2                                        AS Segundo_Nombre,
    v.sexo                                            AS Sexo,
    v.estado_civil                                    AS Estado_civil,
    v.fecha_nacimiento                                AS Fecha_nacimiento,
    v.edad                                            AS Edad,
    v.prefijo                                         AS Prefijo,
    v.unidad_de_negocio                               AS Unidad_de_negocio,
    v.descripcion_unidad_de_negocio                   AS Labor,
    v.reg_empleado                                    AS Reg_Empl,
    v.grupo_pago                                      AS Grupo_pago,
    v.id_puesto                                       AS id_puesto,
    v.descripcion_puesto                              AS Puesto,
    v.descripcion_corta_puesto                        AS descr_corta_puesto,
    pf.posicion                                       AS Id_Posicion,
    v.descripcion_posicion                            AS Posicion,
    v.ft                                              AS FT,
    v.dedicacion                                      AS Dedicacion,
    v.horas_semanales                                 AS Horas_sem,
    v.vinculo                                         AS Vinculo,
    v.fecha_nombramiento                              AS Fecha_Nombramiento,
    v.fecha_ingreso_pucp                              AS Ingreso_PUCP,
    v.fecha_ingreso_proc                              AS Ingreso_Procesos,
    v.ts                                              AS TS,
    v.funcion_puesto                                  AS funcion_puesto,
    v.descripcion_funcion_puesto                      AS Categoria,
    v.familia_puesto                                  AS familia_puesto,
    v.descripcion_familia                             AS Familia_Puesto_1,
    v.descripcion_corta_familia                       AS descr_corta_familia,
    v.unidad_organiz                                  AS Unidad_ORG,
    v.unidad_general                                  AS Unidad_general,
    v.sub_unidad                                      AS Sub_unidad,
    v.seccion                                         AS Seccion,
    v.tipo_sede                                       AS Tipo_unidad,
    v.familia_corto                                   AS familia_corto,
    v.descripcion_unidad_organizativa                 AS descr_unidad_organizativa,
    v.descripcion_corta_unidad                        AS descr_corta_unidad,
    v.descripcion_larga_unidad                        AS descr_larga_unidad,
    v.unidad_padre                                    AS unidad_padre,
    v.posicion_jefe                                   AS Id_Posicion_jefe,
    v.descripcion_posicion_jefe                       AS Posicion_jefe,
    v.apellidos_y_nombres_jefe                        AS Apellidos_y_Nombres_del_jefe,
    v.indicador                                       AS Indicador,
    v.cpj                                             AS CPJ,
    v.ajd                                             AS AJD,
    v.controlable                                     AS Controlable,
    v.apt_seg_vida_accid                              AS apt_seg_vida_accid,
    v.sindicato                                       AS Sindicato,
    v.n_contrato                                      AS Id_Contrato,
    v.fecha_inicio                                    AS Fecha_Inicio,
    v.fecha_fin                                       AS Fecha_Fin,
    v.ts_fecha_fin                                    AS TS_Fecha_Fin,
    v.plantilla                                       AS Plantilla,
    v.tipo_contrato                                   AS Tipo_Contrato,
    v.telefono_1                                      AS Telefono_1,
    v.telefono_2                                      AS Telefono_2,
    v.correo_electronico                              AS Correo_electronico,
    v.unidad                                          AS Unidad,
    v.actividad                                       AS Actividad,
    v.ref_presupuestal                                AS Referencia,
    v.linea_de_accion                                 AS Linea,
    v.sede                                            AS Sede,
    v.tipo_documento                                  AS Tipo_documento,
    v.n_documento                                     AS Documento,
    v.fecha_efectiva                                  AS Fecha_efectiva,
    v.accion                                          AS Accion,

    -- ===== COLUMNAS CALCULADAS PREVIAS =====
    NULL                                              AS correo_privado,
    v.hijos                                           AS Numero_de_hijos,

    CASE
        WHEN LOWER(COALESCE(v.descripcion_puesto, '')) LIKE '%practicante%'
            THEN 'Practicante'
        ELSE 'Administrativo'
    END                                               AS Tipo_de_personal,

    CASE
        WHEN LOWER(COALESCE(v.descripcion_puesto, '')) LIKE '%practicante%' THEN
            CASE
                WHEN LOWER(v.descripcion_puesto) LIKE '%preprofesional%'
                    THEN 'Preprofesional'
                WHEN LOWER(v.descripcion_puesto) LIKE '%profesional%'
                    THEN 'Profesional'
                ELSE NULL
            END
        ELSE NULL
    END                                               AS Modalidad_de_practica,

    -- ===== FECHA CESE REEMPLAZADA Y UNIFICADA =====
    CASE 
        WHEN CAST(v.fecha AS DATE) < CAST(GETDATE() AS DATE) 
            THEN COALESCE(b.fecha_efectiva, v.fecha_fin)
        ELSE v.fecha_fin
    END                                               AS Fecha_cese,

    CASE
        WHEN EXISTS (
                SELECT 1 FROM reporte_presupuestal_h rp
                WHERE rp.fecha = '2025-10-31'
                  AND rp.tipo_de_ejecucion = 'TE_NOM'
                  AND rp.id_empleado  = v.id_empleado
                  AND rp.reg_empleado = v.reg_empleado
             )
             AND EXISTS (
                SELECT 1 FROM personal_activos pa
                WHERE pa.id_empleado  = v.id_empleado
                  AND pa.reg_empleado = v.reg_empleado
             )
            THEN 'SE LE PAGÓ Y ESTÁ ACTIVO HOY'

        WHEN EXISTS (
                SELECT 1 FROM reporte_presupuestal_h rp
                WHERE rp.fecha = '2025-10-31'
                  AND rp.tipo_de_ejecucion = 'TE_NOM'
                  AND rp.id_empleado  = v.id_empleado
                  AND rp.reg_empleado = v.reg_empleado
             )
             AND NOT EXISTS (
                SELECT 1 FROM personal_activos pa
                WHERE pa.id_empleado  = v.id_empleado
                  AND pa.reg_empleado = v.reg_empleado
             )
            THEN 'SE LE PAGÓ Y YA NO ESTÁ ACTIVO HOY'

        WHEN NOT EXISTS (
                SELECT 1 FROM reporte_presupuestal_h rp
                WHERE rp.fecha = '2025-10-31'
                  AND rp.tipo_de_ejecucion = 'TE_NOM'
                  AND rp.id_empleado  = v.id_empleado
                  AND rp.reg_empleado = v.reg_empleado
             )
             AND EXISTS (
                SELECT 1 FROM personal_activos pa
                WHERE pa.id_empleado  = v.id_empleado
                  AND pa.reg_empleado = v.reg_empleado
             )
            THEN 'PERSONAL NUEVO: ACTIVO HOY, NO SE LE PAGÓ EN LA FECHA SOLICITADA'
    END                                               AS situacion,

    -- ===== ESTADO Y MOTIVO DE BAJA =====
    CASE 
        WHEN CAST(v.fecha AS DATE) < CAST(GETDATE() AS DATE) AND b.id_reg IS NOT NULL 
            THEN 'Baja'
        WHEN CAST(v.fecha AS DATE) < CAST(GETDATE() AS DATE) AND b.id_reg IS NULL 
            THEN 'Baja'
        ELSE 'Activo'
    END                                               AS Estado,
    b.descripcion_motivo AS Motivo_de_cese,
    b.fecha_efectiva     AS Fecha_efectiva_baja


/****************************************************************
    CASE 
        WHEN CAST(v.fecha AS DATE) < CAST(GETDATE() AS DATE) 
            THEN COALESCE(b.descripcion_motivo, null)
        ELSE NULL
    END                                               AS Motivo,

    CASE 
        WHEN CAST(v.fecha AS DATE) < CAST(GETDATE() AS DATE) 
            THEN b.fecha_efectiva
        ELSE NULL
    END                                               AS Fecha_efectiva_baja
*****************************************************************/

FROM posiciones_con_fecha_efectiva pf
LEFT JOIN vw_personal_activos_h v
    ON pf.posicion = v.posicion
   AND pf.fecha_efectiva_vista = v.fecha
LEFT JOIN bajas_unicas b
    ON v.id_reg = b.id_reg
   AND v.id_puesto = b.id_puesto
   AND v.unidad_organiz = b.unidad_organiz;
"""

df = pd.read_sql(query, conn)

# carpeta destino
out_dir = "/home/dgth/SIRA/administrativos/data"
os.makedirs(out_dir, exist_ok=True)

# archivo Excel
output = os.path.join(out_dir, "fabric_SIRA.xlsx")

# exportar
df.to_excel(output, index=False, engine="openpyxl")

print(f"Archivo exportado en: {output}")