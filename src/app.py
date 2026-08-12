from pathlib import Path
import sys
import time

import streamlit as st

SRC_DIRECTORY = Path(__file__).resolve().parent
if str(SRC_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SRC_DIRECTORY))

from document_loader import SUPPORTED_EXTENSIONS, extract_paths, extract_records
from foundry_runtime import FoundryRuntime
from rag_engine import FALLBACK_MESSAGE, RAGEngine
from sqlite_store import SQLiteStore

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "data" / "rag_database.db"
DEMO_DIRECTORY = PROJECT_ROOT / "data" / "demo_docs"

st.set_page_config(page_title="Yerel Bilgi Çalışma Alanı", page_icon="📚", layout="wide")


@st.cache_resource
def get_runtime():
    return FoundryRuntime()


@st.cache_resource
def get_engine():
    return RAGEngine(get_runtime(), SQLiteStore(str(DATABASE_PATH)))


def initialise_state():
    defaults = {"messages": [], "chat_history": [], "last_summary": None}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def source_label(source):
    page = source.get("page_number")
    return f"{source['source']}, sayfa {page}" if page else source["source"]


def reset_conversation():
    st.session_state.messages = []
    st.session_state.chat_history = []
    st.session_state.last_summary = None


def index_records(records):
    if not records:
        raise ValueError("Belgelerde indekslenebilir metin bulunamadı.")
    embeddings = get_runtime().embed([record["content"] for record in records])
    store.replace_chunks(
        [record["content"] for record in records],
        embeddings,
        [record["source"] for record in records],
        [record["page_number"] for record in records],
    )
    get_engine().refresh_index()
    reset_conversation()


def render_sources(sources):
    with st.expander("Kullanılan kaynaklar", expanded=False):
        for number, source in enumerate(sources, start=1):
            score = source.get("score")
            score_text = f" · benzerlik {score:.2f}" if score is not None else ""
            st.markdown(f"**[{number}] {source_label(source)}**{score_text}")
            st.caption(source["content"])


store = SQLiteStore(str(DATABASE_PATH))
initialise_state()

st.title("📚 Yerel Bilgi Çalışma Alanı")
st.caption(
    "Belgeleri cihazdan çıkarmadan indeksle, kanıtları ara ve Microsoft Foundry Local ile kaynaklı yanıt al."
)

chat_model_loaded = False
chat_model_cached = False
allow_general_knowledge = False

with st.sidebar:
    st.header("Bilgi tabanı")
    strategy_label = st.selectbox(
        "Metni parçalama yöntemi",
        ["Cümle tabanlı (önerilen)", "Sabit boyutlu"],
        help="Cümle tabanlı yöntem, anlam bütünlüğünü daha iyi korur.",
    )
    strategy = "sentence" if strategy_label.startswith("Cümle") else "fixed"
    uploaded_files = st.file_uploader(
        "PDF, TXT veya Markdown seç",
        type=sorted(extension.lstrip(".") for extension in SUPPORTED_EXTENSIONS),
        accept_multiple_files=True,
    )

    if st.button("Seçili belgeleri indeksle", type="primary", disabled=not uploaded_files):
        try:
            with st.spinner("Belgeler okunuyor ve yerel embedding üretiliyor..."):
                records = []
                for uploaded_file in uploaded_files:
                    records.extend(
                        extract_records(uploaded_file.name, uploaded_file.getvalue(), strategy)
                    )
                index_records(records)
            st.success(f"{len(records)} parça yerel bilgi tabanına kaydedildi.")
        except Exception as error:
            st.error(f"Belgeler hazırlanamadı: {error}")

    demo_paths = sorted(DEMO_DIRECTORY.glob("*.pdf"))
    if st.button("Hazır demo koleksiyonunu aç", disabled=not demo_paths):
        try:
            with st.spinner("Demo koleksiyonu yerel olarak hazırlanıyor..."):
                records, _ = extract_paths(demo_paths, strategy)
                index_records(records)
            st.success(f"{len(demo_paths)} demo belgesi, {len(records)} parça olarak hazır.")
        except Exception as error:
            st.error(f"Demo hazırlanamadı: {error}")

    sources = store.list_sources()
    if sources:
        st.divider()
        st.markdown("**İndekslenen belgeler**")
        for source in sources:
            page_text = f", {source['page_count']} sayfa" if source["page_count"] else ""
            st.caption(f"• {source['source']} — {source['chunk_count']} parça{page_text}")

        if st.button("Bilgi tabanını temizle"):
            store.clear()
            get_engine().refresh_index()
            reset_conversation()
            st.rerun()

    st.divider()
    st.subheader("Yanıt ayarları")
    allow_general_knowledge = st.toggle(
        "Belgede yoksa genel bilgi kullan",
        value=False,
        help=(
            "Kapalıyken yanıtlar yalnızca yüklediğiniz belgelere dayanır. Açıkken Phi-4, "
            "belgede bulunmayan genel soruları 'Genel bilgi:' etiketiyle cevaplayabilir."
        ),
    )
    if allow_general_knowledge:
        st.caption("Genel bilgi modu açık; bu cevaplarda belge kaynağı gösterilmeyebilir.")
    else:
        st.caption("Güvenli mod açık; belgede olmayan bilgi cevaplanmaz.")

    st.divider()
    st.subheader("Sohbet modeli")
    try:
        runtime_status = get_runtime().model_status()
        chat_status = runtime_status["chat"]
        chat_model_loaded = chat_status["loaded"]
        chat_model_cached = chat_status["cached"]
        st.caption(f"CPU varyantı: {chat_status['id']}")
        if chat_model_loaded:
            st.success("Phi-4 bellekte hazır.")
        elif not chat_model_cached:
            st.warning("Phi-4 CPU modeli henüz tamamen indirilmemiş.")
            st.code("python scripts\\download_foundry_models.py", language="powershell")
            st.caption("İndirme tamamlanana kadar kanıt arama ve koleksiyon özeti kullanılabilir.")
        else:
            st.caption("İlk soru model yüklenirken 30–60 saniye sürebilir.")
            if st.button("Sohbet modelini şimdi hazırla"):
                with st.spinner("Phi-4 CPU modeli belleğe alınıyor..."):
                    model_id = get_runtime().warm_chat_model()
                chat_model_loaded = True
                st.success(f"Hazır: {model_id}")
    except Exception as error:
        st.warning(f"Sohbet modeli durumu okunamadı: {error}")

    st.divider()
    if st.button("Sohbet geçmişini temizle"):
        reset_conversation()
        st.rerun()
    st.caption("Manuel `foundry server` veya `foundry model load` komutu gerekmez.")

source_count = len(store.list_sources())
chunk_count = store.count()
metric_columns = st.columns(3)
metric_columns[0].metric("Belge", source_count)
metric_columns[1].metric("Bilgi parçası", chunk_count)
metric_columns[2].metric("Veri konumu", "Bu cihaz")

view = st.radio(
    "Görünüm",
    ["Soru-cevap", "Kanıt arama", "Koleksiyon ve durum"],
    horizontal=True,
    label_visibility="collapsed",
)

if view == "Soru-cevap":
    if not chunk_count:
        st.info("Başlamak için sol panelden belge yükleyin veya hazır demo koleksiyonunu açın.")
    else:
        if not chat_model_cached:
            st.warning(
                "Sohbet modeli henüz tamamlanmadı. Sol paneldeki komutla indirmeyi bitirin; "
                "bu sırada Kanıt arama görünümü çalışmaya devam eder."
            )
        elif not chat_model_loaded:
            st.info(
                "İlk yanıt sırasında Phi-4 CPU modeli belleğe alınır; bu yalnızca ilk soruda "
                "30–60 saniye sürebilir. İsterseniz sol panelden modeli önceden hazırlayın."
            )
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])
                if message.get("sources"):
                    render_sources(message["sources"])
                if message.get("elapsed") is not None:
                    st.caption(f"Yerel işlem süresi: {message['elapsed']:.1f} sn")

        question = st.chat_input("Belgeler hakkında bir soru yazın...")
        if question:
            st.session_state.messages.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.write(question)
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Yerel kaynaklar taranıyor ve yanıt üretiliyor..."):
                        answer, answer_sources, elapsed = get_engine().answer(
                            question,
                            st.session_state.chat_history,
                            history_turns=2,
                            allow_general_knowledge=allow_general_knowledge,
                        )
                    st.write(answer)
                    if answer_sources:
                        render_sources(answer_sources)
                    st.caption(f"Yerel işlem süresi: {elapsed:.1f} sn")
                except Exception as error:
                    answer, answer_sources, elapsed = (
                        f"Yanıt hazırlanamadı: {error}",
                        [],
                        0.0,
                    )
                    st.error(answer)

            st.session_state.chat_history.extend(
                [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
            )
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "sources": answer_sources,
                    "elapsed": elapsed,
                }
            )

elif view == "Kanıt arama":
    st.subheader("Model cevabı olmadan doğrudan kanıt bul")
    st.caption("Bu ekran, hangi metin parçalarının soruyla eşleştiğini ve benzerlik puanını gösterir.")
    with st.form("evidence_search"):
        search_query = st.text_input("Arama sorusu veya anahtar ifade")
        result_count = st.slider("Sonuç sayısı", 1, 8, 5)
        search_submitted = st.form_submit_button("Kaynaklarda ara", disabled=not chunk_count)
    if search_submitted:
        try:
            started_at = time.perf_counter()
            results = get_engine().retrieve(search_query, top_n=result_count)
            elapsed = time.perf_counter() - started_at
            if not results:
                st.warning(FALLBACK_MESSAGE)
            for number, result in enumerate(results, start=1):
                score = result.get("score")
                score_text = f" · benzerlik {score:.3f}" if score is not None else ""
                with st.expander(f"{number}. {source_label(result)}{score_text}", expanded=number == 1):
                    st.write(result["content"])
            st.caption(f"Arama süresi: {elapsed:.2f} sn")
        except Exception as error:
            st.error(f"Arama tamamlanamadı: {error}")

else:
    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Koleksiyon")
        sources = store.list_sources()
        if sources:
            st.dataframe(
                [
                    {
                        "Belge": source["source"],
                        "Parça": source["chunk_count"],
                        "Sayfa": source["page_count"] or "—",
                    }
                    for source in sources
                ],
                width="stretch",
                hide_index=True,
            )
            if st.button("Koleksiyon özeti oluştur"):
                try:
                    with st.spinner("Belge parçalarından kaynaklı özet hazırlanıyor..."):
                        st.session_state.last_summary = get_engine().summarize()
                except Exception as error:
                    st.error(f"Özet oluşturulamadı: {error}")
            if st.session_state.last_summary:
                st.markdown(st.session_state.last_summary)
        else:
            st.info("Henüz indekslenmiş belge yok.")

    with right:
        st.subheader("Yerel çalışma durumu")
        try:
            model_status = get_runtime().model_status()
            for label, status in model_status.items():
                ready = "Hazır" if status["cached"] else "İlk kullanımda indirilecek"
                st.markdown(f"**{label.title()}** — `{status['alias']}`")
                st.caption(
                    f"{status['id']} · {ready}; "
                    f"{'bellekte yüklü' if status['loaded'] else 'bellekte değil'}"
                )
        except Exception as error:
            st.warning(f"Model durumu okunamadı: {error}")
        st.markdown("**Akış**")
        st.code(
            "Belge → chunk → Foundry embedding → SQLite\n"
            "Soru → cosine + BM25 → yeniden sıralama\n"
            "Kanıt → Foundry yerel LLM → kaynaklı yanıt"
        )