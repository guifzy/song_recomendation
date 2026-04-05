# Sistema de Recomendação Musical com FastAPI

Sistema de recomendação de músicas com FastAPI.

---

## Início Rápido

### 1. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 2. Iniciar o Servidor

```bash
uvicorn main:app --reload
```

O servidor estará disponível em: **http://localhost:8000**

### 3. Acessar Documentação

- **Swagger UI (interativo)**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Estrutura dos Arquivos em `src/`

### **`__init__.py`** (2 linhas)

Exporta a aplicação FastAPI para uso externo.

```python
from .api import app
__all__ = ["app"]
```

---

### **`config.py`** (32 linhas)

Centraliza constantes, caminhos e configurações do projeto.

**Contém:**

- `BASE_DIR` - Diretório raiz do projeto
- `DATA_FILE` - Caminho do dataset CSV
- `INTERACTIONS_FILE` - Caminho para dados simulados persistidos
- `FEATURES` - Lista de 10 características musicais (BPM, Energia, Danceabilidade, etc.)
- `COLUMN_RENAMES` - Mapeamento de nomes originais para padronizados

**Uso:** Consultado por outros módulos para configurações centralizadas.

---

### **`schemas.py`** (12 linhas)

Define modelos Pydantic para validação de entrada das requisições.

**Modelos:**

- `GenreArtistRequest` - Validação para `/recommendations/genre-artist`

  - `genre` (opcional): Filtro por gênero
  - `artist` (opcional): Filtro por artista
  - `limit` (padrão: 5): Limite de resultados (1-50)
- `HybridRequest` - Validação para `/recommendations/hybrid`

  - `song_title`: Título da música (obrigatório)
  - `user_id`: ID do usuário (obrigatório)
  - `content_weight` (padrão: 0.7): Peso content-based
  - `collab_weight` (padrão: 0.3): Peso colaborativo
  - `limit` (padrão: 5): Limite de resultados

**Uso:** Validação automática em endpoints POST.

---

### **`data_loader.py`** (60 linhas)

Funções utilitárias para carregar e processar dados. **Sem estado** (funções puras).

**Funções:**

1. **`load_music_dataframe()`**

   - Carrega CSV e renomeia colunas
   - Retorna: DataFrame com 603 músicas
2. **`build_scaled_dataframe(df)`**

   - Normaliza (MinMaxScaler) as 10 características
   - Retorna: DataFrame normalizado [0,1]
3. **`build_content_similarity(scaled_df)`**

   - Calcula matriz de similaridade (603×603)
   - Usa: Cosine similarity
   - Retorna: Array NumPy [603, 603]
4. **`load_or_create_interactions(df, users_count=20, samples_per_user=10)`**

   - Carrega dados fictícios do arquivo (se existir)
   - Ou cria 20 usuários × 10 músicas = 200 interações
   - Salva em: `storage/simulated_interactions.csv`
   - Retorna: DataFrame com colunas (user, item, rating)
5. **`build_collaborative_structures(interactions_df)`**

   - Constrói estruturas para recomendação colaborativa
   - Retorna tupla:
     - `user_items` (Dict): Quais músicas cada usuário ouviu
     - `cooccurrence` (Dict): Grafo de co-ocorrência
     - `popularity_counts` (Dict): Popularidade de cada música
6. **`safe_normalize(scores)`**

   - Normaliza dicionário de scores para [0,1]
   - Trata casos onde min=max
   - Retorna: Dict normalizado

**Uso:** Chamadas no `RecommendationService.__init__()` durante startup.

---

### **`recommender_service.py`** (105 linhas)

Classe principal com a lógica de recomendação. **Inicializada uma única vez** no startup.

**Classe: `RecommendationService`**

**Inicialização** (`__init__`):

```python
def __init__(self):
    self.df = load_music_dataframe()  # 603 músicas
    self.scaled_df = build_scaled_dataframe(self.df)  # Normalizado
    self.base_similarity = build_content_similarity(self.scaled_df)  # 603×603 matrix
    self.title_to_idx = {...}  # Índice para lookups rápidos
    interactions_df = load_or_create_interactions(self.df)
    self.user_items, self.cooccurrence, self.popularity_counts = build_collaborative_structures(...)
```

**Tudo armazenado em `app.state.recommender` no startup.**

**Métodos:**

1. **`content_based(song_title, limit=5, weights=None)`** → `list`

   - Encontra músicas similares por características
   - Usa matriz pré-calculada
   - Pesos customizados: `{"BPM": 1.5, "Energy": 2.0}`
2. **`genre_artist(genre, artist, limit=5)`** → `list`

   - Filtra por gênero e/ou artista
   - Ordena por popularidade
3. **`collaborative(user_id, limit=5)`** → `list`

   - Recomenda por co-ocorrência simples
   - Usuários que ouviram X também ouviram Y
4. **`hybrid(song_title, user_id, content_weight, collab_weight, limit)`** → `list`

   - Combina scores de content-based e colaborativo
   - Pesos configuráveis (padrão: 0.7 / 0.3)
5. **`popular(year=None, genre=None, limit=5)`** → `list`

   - Retorna músicas mais populares
   - Filtros opcionais: ano, gênero

---

### **`api.py`** (92 linhas)

Define os 5 endpoints FastAPI. **Usa `RecommendationService` do `app.state`**.

**Evento Startup:**

```python
@app.on_event("startup")
def startup_event():
    app.state.recommender = RecommendationService()  # Inicializa 1x
```

**5 Endpoints:**

1. **`GET /recommendations/content-based/{song_title}`**

   - Parâmetros: `limit`, `weights` (JSON)
   - Retorna: Músicas similares com score
2. **`POST /recommendations/genre-artist`**

   - Body: `GenreArtistRequest`
   - Retorna: Músicas por gênero/artista ordenadas por popularidade
3. **`GET /recommendations/collaborative/{user_id}`**

   - Parâmetros: `limit`
   - Retorna: Recomendações por co-ocorrência
4. **`POST /recommendations/hybrid`**

   - Body: `HybridRequest`
   - Retorna: Combinação ponderada de content-based + colaborativo
5. **`GET /recommendations/popular`**

   - Parâmetros: `year`, `genre`, `limit`
   - Retorna: Músicas populares

**Como funciona:**

```python
def handler(request: Request, ...):
    service = request.app.state.recommender  # Busca instância pré-criada
    return service.content_based(...)  # Reutiliza dados pré-calculados
```

---

### **`sis_recomendacao.py`** (1 linha)

Apenas re-exporta o app de `api.py`.

```python
from .api import app
```

---

## Fluxo de Dados

```
1. Server inicia
        ↓
2. @app.on_event("startup") 
        ↓
3. RecommendationService.__init__()
   ├─ load_music_dataframe()           → DataFrame (603 músicas)
   ├─ build_scaled_dataframe()         → Normaliza [0,1]
   ├─ build_content_similarity()       → Matriz 603×603
   ├─ load_or_create_interactions()    → 200 interações fictícias
   └─ build_collaborative_structures() → Grafo cooccurrence
        ↓
4. Armazena em app.state.recommender
        ↓
5. Requisição chega
   ├─ GET /recommendations/...
   └─ Handler busca: request.app.state.recommender
          └─ Usa dados pré-calculados
             ↓
             Retorna resultado
```

---

## Arquivo `main.py`

Ponto de entrada único:

```python
from src.api import app
```

Execute com:

```bash
uvicorn main:app --reload
```

Dependências necessárias:

```
fastapi
uvicorn
pandas
numpy
scikit-learn
pypdf
```
