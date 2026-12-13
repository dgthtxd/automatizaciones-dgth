import os
import sys
import json
import time
import unicodedata
from difflib import SequenceMatcher

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

URL = "https://drh.pucp.edu.pe/psp/HR91PRD/EMPLOYEE/HRMS/c/ADMINISTER_WORKFORCE_(GBL).IDENTIFICATN_DATA.GBL?FolderPath=PORTAL_ROOT_OBJECT.HC_WORKFORCE_ADMINISTRATION.CO_PERSONAL_INFORMATION.HC_CITIZENSHIP.HC_IDENTIFICATN_DATA_GBL5&IsFolder=false&IgnoreParamTempl=FolderPath%2cIsFolder"

PAISES = """
ABW|Aruba
AFG|Afganistán
AGO|Angola
AIA|Anguila
ALA|Islas de Aland
ALB|Albania
AND|Andorra
ANT|Antillas Neerlandesas
ARE|Emiratos Árabes Unidos
ARG|Argentina
ARM|Armenia
ASM|Samoa Americana
ATA|Antártida
ATF|Tierras Australes Francesas
ATG|Antigua y Barbuda
AUS|Australia
AUT|Austria
AZE|Azerbayán
BDI|Burundi
BEL|Bélgica
BEN|Benín
BFA|Burkina Faso
BGD|Bangladesh
BGR|Bulgaria
BHR|Bahrein
BHS|Bahamas
BIH|Bosnia-Herzegovina
BLM|San Bartolomé
BLR|Belarús (Bielorrusia)
BLZ|Belice
BMU|Bermudas
BOL|Bolivia
BRA|Brasil
BRB|Barbados
BRN|Brunei Darussalam
BTN|Bután
BVT|Isla Bouvet
BWA|Botswana
CAF|República Centroafricana
CAN|Canadá
CCK|Islas Cocos
CHE|Suiza
CHL|Chile
CHN|China
CIV|Costa Marfil
CMR|Camerún
COD|República Democrática Congo
COG|Congo
COK|Islas Cook
COL|Colombia
COM|Comores
CPV|Cabo Verde
CRI|Costa Rica
CUB|Cuba
CXR|Isla Navidad
CYM|Islas Caimanes
CYP|Chipre
CZE|República Checa
DEU|Alemania
DJI|Djibuti
DMA|Dominica
DNK|Dinamarca
DOM|República Dominicana
DZA|Argelia
ECU|Ecuador
EGY|Egipto
ENG|Inglaterra
ERI|Eritrea
ESH|Sáhara Occidental
ESP|España
EST|Estonia
ETH|Etiopía
FIN|Finlandia
FJI|Fidji
FLK|Islas Malvinas
FRA|Francia
FRO|Islas Feroe
FSM|Estados Federados Micronesia
GAB|Gabón
GBR|Reino Unido
GEO|Georgia
GGY|Guernsey
GHA|Ghana
GIB|Gibraltar
GIN|Guinea
GLP|Guadalupe
GMB|Gambia
GNB|Guinea-Bissau
GNQ|Guinea Ecuatorial
GRC|Grecia
GRD|Granada
GRL|Groenlandia
GTM|Guatemala
GUF|Guayana Francesa
GUM|Guam
GUY|Guayana
HKG|Hong-Kong
HMD|Islas Heard y McDonald
HND|Honduras
HRV|Croacia
HTI|Haití
HUN|Hungría
IDN|Indonesia
IMN|Isla de Man
IND|India
IOT|Terr Británico Océano Índico
IRL|Irlanda
IRN|Irán (República Islámica)
IRQ|Iraq
ISL|Islandia
ISR|Israel
ITA|Italia
JAM|Jamaica
JEY|Jersey
JOR|Jordania
JPN|Japón
KAZ|Kazajistán
KEN|Kenia
KGZ|Kirghzistán
KHM|Camboya
KIR|Kiribati
KNA|San Cristóbal y Nieves
KOR|República Corea
KOS|Kosovo
KWT|Kuwait
LAO|Rep Democrática Popular Laos
LBN|Líbano
LBR|Liberia
LBY|Libia, Jamahiriya Árabe
LCA|Santa Lucía
LIE|Liechtenstein
LKA|Sri Lanka
LSO|Lesotho
LTU|Lituania
LUX|Luxemburgo
LVA|Letonia
MAC|Macao
MAF|San Martín
MAR|Marruecos
MCO|Mónaco
MDA|República Moldavia
MDG|Madagascar
MDV|Maldivas
MEX|México
MHL|Islas Marshall
MKD|Ex-Repúb Yugoslava Macedonia
MLI|Malí
MLT|Malta
MMR|Myanmar
MNE|República de Montenegro
MNG|Mongolia
MNP|Islas Marianas Norte
MOZ|Mozambique
MRT|Mauritania
MSR|Montserrat
MTQ|Martinica
MUS|Mauricio
MWI|Malawi
MYS|Malasia
MYT|Mayotte
NAM|Namibia
NCL|Nueva Caledonia
NER|Níger
NFK|Isla Norfolk
NGA|Nigeria
NIC|Nicaragua
NIR|Irlanda del Norte
NIU|Niue
NLD|Países Bajos
NOR|Noruega
NPL|Nepal
NRU|Nauru
NZL|Nueva Zelanda
OMN|Omán
PAK|Pakistán
PAN|Panamá
PCN|Pitcairn
PER|Perú
PHL|Filipinas
PLW|Palaos
PNG|Papúa Nueva Guinea
POL|Polonia
PRI|Puerto Rico
PRK|Rep Popular Democrática Corea
PRT|Portugal
PRY|Paraguay
PSE|Palestina, Terr Ocupados
PYF|Polinesia Francesa
QAT|Qatar
REU|Reunión
ROU|Rumanía
RUS|Federación Rusia
RWA|Ruanda
SAU|Arabia Saudí
SCT|Escocia
SDN|Sudán
SEN|Senegal
SGP|Singapur
SGS|Georgia Sur/ Islas Sandwich
SHN|Santa Helena
SJM|Svalbard y Juan Mayen
SLB|Islas Salomón
SLE|Sierra Leona
SLV|El Salvador
SMR|San Marino
SOM|Somalia
SPM|San Pedro y Miquelón
SRB|República de Serbia
STP|Santo Tomás y Príncipe
SUR|Surinam
SVK|Eslovaquia
SVN|Eslovenia
SWE|Suecia
SWZ|Suazilandia
SYC|Seychelles
SYR|República Árabe Siria
TCA|Islas Turks y Caicos
TCD|Chad
TGO|Togo
THA|Tailandia
TJK|Tajikistán
TKL|Tokelau
TKM|Turquestán
TLS|Timor Oriental
TON|Tonga
TTO|Trinidad y Tobago
TUN|Túnez
TUR|Turquía
TUV|Tuvalu
TWN|Taiwán
TZA|República Unida Tanzania
UGA|Uganda
UKR|Ucrania
UMI|Islas Menores Alejadas EE.UU.
URY|Uruguay
USA|Estados Unidos
UZB|Uzbekistán
VAT|Santa Sede (Est Cdad Vaticano)
VCT|San Vicente y Granadinas
VEN|Venezuela
VGB|Islas Vírgenes Británicas
VIR|Islas Vírgenes (USA)
VNM|Vietnam
VUT|Vanuatu
WAL|Gales
WLF|Wallis y Fortuna
WSM|Samoa
YEM|Yemen
YUG|Yugoslavia
ZAF|África Sur
ZMB|Zambia
ZWE|Zimbabue
"""

GENTILICIOS = {
    "ARUBENO": "ABW",
    "ARUBENA": "ABW",
    "AFGANO": "AFG",
    "AFGANA": "AFG",
    "ANGOLENO": "AGO",
    "ANGOLENA": "AGO",
    "ALBANES": "ALB",
    "ALBANESA": "ALB",
    "ANDORRANO": "AND",
    "ANDORRANA": "AND",
    "EMIRATI": "ARE",
    "ARGENTINO": "ARG",
    "ARGENTINA": "ARG",
    "ARMENIO": "ARM",
    "ARMENIA": "ARM",
    "AUSTRALIANO": "AUS",
    "AUSTRALIANA": "AUS",
    "AUSTRIACO": "AUT",
    "AUSTRIACA": "AUT",
    "AZERBAIYANO": "AZE",
    "AZERBAIYANA": "AZE",
    "BELGA": "BEL",
    "BOLIVIANO": "BOL",
    "BOLIVIANA": "BOL",
    "BRASILENO": "BRA",
    "BRASILENA": "BRA",
    "BRASILERO": "BRA",
    "BRASILERA": "BRA",
    "CANADIENSE": "CAN",
    "SUIZO": "CHE",
    "SUIZA": "CHE",
    "CHILENO": "CHL",
    "CHILENA": "CHL",
    "CHINO": "CHN",
    "CHINA": "CHN",
    "COLOMBIANO": "COL",
    "COLOMBIANA": "COL",
    "COSTARRICENSE": "CRI",
    "CUBANO": "CUB",
    "CUBANA": "CUB",
    "CHECO": "CZE",
    "CHECA": "CZE",
    "ALEMAN": "DEU",
    "ALEMANA": "DEU",
    "DANES": "DNK",
    "DANESA": "DNK",
    "DOMINICANO": "DOM",
    "DOMINICANA": "DOM",
    "ARGELINO": "DZA",
    "ARGELINA": "DZA",
    "ECUATORIANO": "ECU",
    "ECUATORIANA": "ECU",
    "EGIPCIO": "EGY",
    "EGIPCIA": "EGY",
    "INGLES": "ENG",
    "INGLESA": "ENG",
    "ESPANOL": "ESP",
    "ESPANOLA": "ESP",
    "FINLANDES": "FIN",
    "FINLANDESA": "FIN",
    "FRANCES": "FRA",
    "FRANCESA": "FRA",
    "BRITANICO": "GBR",
    "BRITANICA": "GBR",
    "GEORGIANO": "GEO",
    "GEORGIANA": "GEO",
    "GHANES": "GHA",
    "GHANESA": "GHA",
    "GUATEMALTECO": "GTM",
    "GUATEMALTECA": "GTM",
    "HONDURENO": "HND",
    "HONDURENA": "HND",
    "CROATA": "HRV",
    "HAITIANO": "HTI",
    "HAITIANA": "HTI",
    "HUNGARO": "HUN",
    "HUNGARA": "HUN",
    "INDONESIO": "IDN",
    "INDONESIA": "IDN",
    "INDIO": "IND",
    "INDIA": "IND",
    "IRLANDES": "IRL",
    "IRLANDESA": "IRL",
    "IRANI": "IRN",
    "IRAQUI": "IRQ",
    "ISLANDES": "ISL",
    "ISLANDESA": "ISL",
    "ISRAELI": "ISR",
    "ITALIANO": "ITA",
    "ITALIANA": "ITA",
    "JAMAIQUINO": "JAM",
    "JAMAIQUINA": "JAM",
    "JORDANO": "JOR",
    "JORDANA": "JOR",
    "JAPONES": "JPN",
    "JAPONESA": "JPN",
    "KAZAJO": "KAZ",
    "KAZAJA": "KAZ",
    "KENIANO": "KEN",
    "KENIANA": "KEN",
    "CAMBOYANO": "KHM",
    "CAMBOYANA": "KHM",
    "SURCOREANO": "KOR",
    "SURCOREANA": "KOR",
    "COREANO": "KOR",
    "COREANA": "KOR",
    "NORCOREANO": "PRK",
    "NORCOREANA": "PRK",
    "KOSOVAR": "KOS",
    "KUWAITI": "KWT",
    "LIBANES": "LBN",
    "LIBANESA": "LBN",
    "LIBERIANO": "LBR",
    "LIBERIANA": "LBR",
    "LIBIO": "LBY",
    "LIBIA": "LBY",
    "LITUANO": "LTU",
    "LITUANA": "LTU",
    "LUXEMBURGUES": "LUX",
    "LUXEMBURGUESA": "LUX",
    "LETON": "LVA",
    "LETONA": "LVA",
    "MARROQUI": "MAR",
    "MONEGASCO": "MCO",
    "MONEGASCA": "MCO",
    "MOLDAVO": "MDA",
    "MOLDAVA": "MDA",
    "MEXICANO": "MEX",
    "MEXICANA": "MEX",
    "MALTES": "MLT",
    "MALTESA": "MLT",
    "BIRMANO": "MMR",
    "BIRMANA": "MMR",
    "MONTENEGRINO": "MNE",
    "MONTENEGRINA": "MNE",
    "MONGOL": "MNG",
    "MONGOLA": "MNG",
    "MOZAMBIQUENO": "MOZ",
    "MOZAMBIQUENA": "MOZ",
    "MAURITANO": "MRT",
    "MAURITANA": "MRT",
    "MALASIO": "MYS",
    "MALASIA": "MYS",
    "NAMIBIO": "NAM",
    "NAMIBIA": "NAM",
    "NIGERINO": "NER",
    "NIGERINA": "NER",
    "NIGERIANO": "NGA",
    "NIGERIANA": "NGA",
    "NICARAGUENSE": "NIC",
    "NEERLANDES": "NLD",
    "NEERLANDESA": "NLD",
    "HOLANDES": "NLD",
    "HOLANDESA": "NLD",
    "NORUEGO": "NOR",
    "NORUEGA": "NOR",
    "NEPALI": "NPL",
    "NEOZELANDES": "NZL",
    "NEOZELANDESA": "NZL",
    "OMANI": "OMN",
    "PAKISTANI": "PAK",
    "PANAMENO": "PAN",
    "PANAMENA": "PAN",
    "PERUANO": "PER",
    "PERUANA": "PER",
    "FILIPINO": "PHL",
    "FILIPINA": "PHL",
    "POLACO": "POL",
    "POLACA": "POL",
    "PUERTORRIQUENO": "PRI",
    "PUERTORRIQUENA": "PRI",
    "PORTUGUES": "PRT",
    "PORTUGUESA": "PRT",
    "PARAGUAYO": "PRY",
    "PARAGUAYA": "PRY",
    "PALESTINO": "PSE",
    "PALESTINA": "PSE",
    "CATARI": "QAT",
    "RUMANO": "ROU",
    "RUMANA": "ROU",
    "RUSO": "RUS",
    "RUSA": "RUS",
    "SAUDI": "SAU",
    "SAUDITA": "SAU",
    "ESCOCES": "SCT",
    "ESCOCESA": "SCT",
    "SUDANES": "SDN",
    "SUDANESA": "SDN",
    "SENEGALES": "SEN",
    "SENEGalesA": "SEN",
    "SINGAPURENSE": "SGP",
    "SALVADORENO": "SLV",
    "SALVADORENA": "SLV",
    "SERBIO": "SRB",
    "SERBIA": "SRB",
    "ESLOVACO": "SVK",
    "ESLOVACA": "SVK",
    "ESLOVENO": "SVN",
    "ESLOVENA": "SVN",
    "SUECO": "SWE",
    "SUECA": "SWE",
    "SIRIO": "SYR",
    "SIRIA": "SYR",
    "TAILANDES": "THA",
    "TAILANDESA": "THA",
    "TUNECINO": "TUN",
    "TUNECINA": "TUN",
    "TURCO": "TUR",
    "TURCA": "TUR",
    "TAIWANES": "TWN",
    "TAIWANESA": "TWN",
    "TANZANO": "TZA",
    "TANZANA": "TZA",
    "UGANDES": "UGA",
    "UGANDESA": "UGA",
    "UCRANIANO": "UKR",
    "UCRANIANA": "UKR",
    "URUGUAYO": "URY",
    "URUGUAYA": "URY",
    "ESTADOUNIDENSE": "USA",
    "NORTEAMERICANO": "USA",
    "NORTEAMERICANA": "USA",
    "UZBEKO": "UZB",
    "UZBEKA": "UZB",
    "VENEZOLANO": "VEN",
    "VENEZOLANA": "VEN",
    "VIETNAMITA": "VNM",
    "GALES": "WAL",
    "GALESA": "WAL",
    "YEMENI": "YEM",
    "YUGOSLAVO": "YUG",
    "YUGOSLAVA": "YUG",
    "SUDAFRICANO": "ZAF",
    "SUDAFRICANA": "ZAF",
    "ZAMBIANO": "ZMB",
    "ZAMBIANA": "ZMB",
    "ZIMBABUENSE": "ZWE"
}


def limpiar(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def normalizar(valor):
    texto = limpiar(valor).upper()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )
    return " ".join(texto.split())


mapa_paises = {}
descripciones = {}

for linea in PAISES.strip().splitlines():
    codigo, descripcion = linea.split("|", 1)
    mapa_paises[normalizar(codigo)] = codigo
    mapa_paises[normalizar(descripcion)] = codigo
    descripciones[codigo] = normalizar(descripcion)


def obtener_codigo_nacionalidad(valor):
    valor_normalizado = normalizar(valor)

    if not valor_normalizado:
        raise ValueError("No se recibió nacionalidad")

    if valor_normalizado in GENTILICIOS:
        return GENTILICIOS[valor_normalizado]

    if valor_normalizado in mapa_paises:
        return mapa_paises[valor_normalizado]

    mejor_codigo = ""
    mejor_puntaje = 0

    for codigo, descripcion in descripciones.items():
        puntaje = SequenceMatcher(
            None,
            valor_normalizado,
            descripcion
        ).ratio()

        if puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor_codigo = codigo

    if mejor_puntaje >= 0.67:
        return mejor_codigo

    raise ValueError(f"Nacionalidad no reconocida: {valor}")


payload = json.loads(sys.argv[1])
data = payload.get("query", payload)

usuario = os.environ["CENTURIA_USER"]
clave = os.environ["CENTURIA_PASS"]
id_pucp = limpiar(data.get("id_pucp"))
nacionalidad = limpiar(
    data.get("nacionalidad", data.get("Nacionalidad", ""))
)

if not id_pucp:
    raise ValueError("No se recibió id_pucp")

codigo_nacionalidad = obtener_codigo_nacionalidad(nacionalidad)

options = Options()
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--disable-gpu")
options.add_argument("--window-size=1920,1080")

driver = None

try:
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    wait = WebDriverWait(driver, 30)

    driver.get("https://centuria.pucp.edu.pe/")

    wait.until(
        EC.element_to_be_clickable((
            By.CSS_SELECTOR,
            "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > div"
        ))
    ).click()

    wait.until(
        EC.element_to_be_clickable((
            By.CSS_SELECTOR,
            "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > ul > li:nth-child(2)"
        ))
    ).click()

    wait.until(
        EC.element_to_be_clickable((By.ID, "userid"))
    ).send_keys(usuario)

    driver.find_element(By.ID, "pwd").send_keys(clave)

    wait.until(
        EC.element_to_be_clickable((
            By.CSS_SELECTOR,
            "#app > main > div > div:nth-child(2) > div > form > button"
        ))
    ).click()

    time.sleep(3)

    driver.get(URL)

    driver.switch_to.default_content()

    wait.until(
        EC.frame_to_be_available_and_switch_to_it((
            By.NAME,
            "TargetContent"
        ))
    )

    campo_id = wait.until(
        EC.element_to_be_clickable((
            By.ID,
            "PERALL_SEC_SRCH_EMPLID"
        ))
    )

    campo_id.clear()
    campo_id.send_keys(id_pucp)

    driver.execute_script(
        "submitAction_win0(document.win0, '#ICSearch');"
    )

    time.sleep(3)

    driver.switch_to.default_content()

    wait.until(
        EC.frame_to_be_available_and_switch_to_it((
            By.NAME,
            "TargetContent"
        ))
    )

    campo_nacionalidad = wait.until(
        EC.element_to_be_clickable((
            By.ID,
            "CITIZENSHIP_COUNTRY$0"
        ))
    )

    campo_nacionalidad.clear()
    campo_nacionalidad.send_keys(codigo_nacionalidad)

    driver.execute_script(
        """
        if (typeof addchg_win0 === 'function') {
            addchg_win0(arguments[0]);
        }

        arguments[0].dispatchEvent(
            new Event('input', {bubbles: true})
        );

        arguments[0].dispatchEvent(
            new Event('change', {bubbles: true})
        );

        arguments[0].dispatchEvent(
            new Event('blur', {bubbles: true})
        );
        """,
        campo_nacionalidad
    )

    driver.execute_script(
        "setSaveText_win0('Guardando...');"
        "submitAction_win0(document.win0, '#ICSave');"
    )

    time.sleep(5)

    print(json.dumps({
        "ok": True,
        "id_pucp": id_pucp,
        "nacionalidad": nacionalidad,
        "codigo_nacionalidad": codigo_nacionalidad
    }, ensure_ascii=False))

except Exception as error:
    print(json.dumps({
        "ok": False,
        "error": str(error)
    }, ensure_ascii=False), file=sys.stderr)

    sys.exit(1)

finally:
    if driver:
        driver.quit()