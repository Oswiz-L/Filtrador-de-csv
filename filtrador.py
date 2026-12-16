import os
import glob
import pandas as pd

# ==============================================================================
# CONFIGURACIÓN
# ==============================================================================
# Cambia esto por la ruta donde tienes tus archivos CSV. '.' es la carpeta actual.
CARPETA_ENTRADA = "./mis_archivos_excel" 
CARPETA_SALIDA = "./archivos_filtrados"

# Crear la carpeta de salida si no existe
os.makedirs(CARPETA_SALIDA, exist_ok=True)

# Términos de búsqueda para CDMX / DF
terminos_exactos = ['cdmx', 'df']
terminos_parciales = ['distrito federal', 'mexico city', 'ciudad de mexico', 'ciudad de méxico']

# ==============================================================================
# PROCESAMIENTO DE ARCHIVOS
# ==============================================================================
# Busca todos los archivos .csv en la carpeta de entrada
archivos = glob.glob(os.path.join(CARPETA_ENTRADA, "*.csv"))

if not archivos:
    print(f"❌ No se encontraron archivos CSV en '{CARPETA_ENTRADA}'. Revisa la ruta.")
else:
    print(f"📂 Se encontraron {len(archivos)} archivos CSV para procesar.\n")

for archivo in archivos:
    nombre_archivo = os.path.basename(archivo)
    print(f"Procesando: {nombre_archivo}...")
    
    # Intentar leer el CSV probando distintas codificaciones (por los acentos)
    df = None
    for encoding in ['utf-8-sig', 'latin1', 'utf-8']:
        try:
            # sep=None junto con engine='python' detecta automáticamente si usa coma o punto y coma
            df = pd.read_csv(archivo, sep=None, engine='python', encoding=encoding)
            break # Si lo lee con éxito, rompe el bucle
        except Exception:
            continue
            
    if df is None:
        print(f"❌ Error: No se pudo leer {nombre_archivo}. Puede estar dañado o usar un formato extraño.\n")
        continue
        
    filas_originales = len(df)
    
    # 1. FILTRAR CDMX / DISTRITO FEDERAL
    # Detectar columnas dinámicamente (City, State, Ciudad, Estado, etc.)
    columnas_filtro = [
        col for col in df.columns 
        if any(palabra in str(col).lower() for palabra in ['city', 'ciudad', 'state', 'estado'])
    ]
    
    # Máscara: inicia en False para todas las filas
    filas_a_eliminar = pd.Series(False, index=df.index)
    
    for col in columnas_filtro:
        # Limpiamos el texto de la columna
        valores_limpios = df[col].astype(str).str.lower().str.strip()
        
        # Coincidencias
        match_exacto = valores_limpios.isin(terminos_exactos)
        match_parcial = valores_limpios.str.contains('|'.join(terminos_parciales), na=False)
        
        filas_a_eliminar = filas_a_eliminar | match_exacto | match_parcial
        
    # Filtrar (quitar los de CDMX/DF)
    df_filtrado = df[~filas_a_eliminar]
    
    # 2. QUITAR DUPLICADOS (COPIAS)
    # Buscamos la columna de Email de forma flexible
    columna_email = [col for col in df_filtrado.columns if 'email' in str(col).lower()]
    
    if columna_email:
        # Elimina duplicados basados en el correo electrónico
        df_filtrado = df_filtrado.drop_duplicates(subset=[columna_email[0]], keep='first')
    else:
        # Si no detecta columna de email, elimina filas que sean idénticas en todo
        df_filtrado = df_filtrado.drop_duplicates(keep='first')
        
    filas_finales = len(df_filtrado)
    eliminadas = filas_originales - filas_finales
    
    # 3. GUARDAR EL RESULTADO COMO CSV
    ruta_salida = os.path.join(CARPETA_SALIDA, f"limpio_{nombre_archivo}")
    # Guardamos con utf-8-sig para que Excel lo abra perfecto y no rompa los acentos ni la 'ñ'
    df_filtrado.to_csv(ruta_salida, index=False, encoding='utf-8-sig')
    
    print(f"   ✓ ¡Listo! Filas originales: {filas_originales} | Filas finales: {filas_finales} (Se eliminaron {eliminadas})\n")

print("✨ Proceso terminado con éxito. Revisa la carpeta 'archivos_filtrados'.")