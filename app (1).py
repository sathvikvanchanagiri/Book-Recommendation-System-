
import streamlit as st
import pandas as pd
from pathlib import Path

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Bookly | Discover Your Next Read",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed"
)

BASE_DIR = Path(__file__).parent

# ==========================================
# 2. CUSTOM CSS DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #ffffff;
    color: #242424;
}

.block-container {
    max-width: 1200px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

header[data-testid="stHeader"] {
    background: white;
}

.nav-title {
    font-size: 30px;
    font-weight: 850;
    color: #294c3c;
    letter-spacing: -1px;
}

.nav-subtitle {
    font-size: 12px;
    color: #89938c;
}

.hero {
    background: #f5f4ed;
    padding: 55px 25px;
    border-radius: 18px;
    text-align: center;
    margin: 25px 0 30px 0;
}

.hero h1 {
    color: #243b32;
    font-size: 43px;
    font-weight: 800;
}

.hero p {
    color: #66736a;
    font-size: 17px;
}

.section-title {
    font-size: 26px;
    font-weight: 750;
    color: #243b32;
    margin-top: 25px;
    margin-bottom: 15px;
}

.book-title {
    font-size: 15px;
    font-weight: 700;
    color: #243b32;
    min-height: 42px;
}

.book-author {
    font-size: 13px;
    color: #7b817c;
}

div[data-testid="stImage"] img {
    border-radius: 8px;
    object-fit: contain;
}

div[data-testid="stTextInput"] input {
    border-radius: 10px;
    padding: 13px;
}

.stButton button {
    background: #294c3c;
    color: white;
    border-radius: 8px;
    border: none;
}

.stButton button:hover {
    background: #426b55;
    color: white;
}

div[data-testid="stRadio"] label {
    color: #294c3c;
}

.footer {
    text-align: center;
    color: #89938c;
    padding: 20px;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. LOAD DATASETS
# ==========================================

@st.cache_data
def load_file(filename):

    file_path = BASE_DIR / filename

    if not file_path.exists():
        return pd.DataFrame()

    try:

        if file_path.suffix.lower() in [".xls", ".xlsx"]:
            return pd.read_excel(file_path)

        return pd.read_csv(
            file_path,
            low_memory=False
        )

    except Exception as error:

        st.error(f"Error loading {filename}: {error}")

        return pd.DataFrame()


@st.cache_data
def read_catalog(path, modified_ns):
    with path.open("rb") as f:
        compression = "gzip" if f.read(2) == b"\x1f\x8b" else None
    for encoding in ("utf-8-sig", "latin1"):
        try:
            options = dict(compression=compression, encoding=encoding, low_memory=False)
            header = pd.read_csv(path, nrows=0, **options)
            sep = ";" if len(header.columns) == 1 and ";" in header.columns[0] else ","
            frame = pd.read_csv(path, sep=sep, **options)
            break
        except UnicodeDecodeError:
            if encoding == "latin1":
                raise
    frame.columns = frame.columns.str.strip()
    if frame.empty:
        raise ValueError("The catalog has no book rows.")
    if not {"Book-Title", "Book-Author"}.issubset(frame.columns):
        raise ValueError("Expected Book-Title and Book-Author columns. Check the CSV header and delimiter.")
    return frame

def find_catalog(root):
    folders = [root] + [p for p in root.iterdir() if p.is_dir() and p.name.lower() in ("data","dataset","datasets")]
    for folder in folders:
        files = {p.name.lower(): p for p in folder.iterdir() if p.is_file()}
        for name in ("books.csv.gz", "books.gz", "books.csv"):
            if name in files:
                return files[name]
    raise FileNotFoundError("No Books.csv.gz or Books.csv found beside app.py or in data, dataset or datasets. Check the deployed GitHub branch and filename.")

try:
    catalog = find_catalog(BASE_DIR)
    books = read_catalog(catalog, catalog.stat().st_mtime_ns)
except Exception as exc:
    st.error(f"Bookly catalog v2 — {type(exc).__name__}: {exc}")
    st.stop()


model_files = {
    "Popularity-Based": "Popularity_Recommendations.xls",
    "Content-Based": "Content_Based_Recommendations.xls",
    "Item-Based": "Item_Based_Recommendations.xls",
    "User-Based": "User_Based_Recommendations.xls",
    "SVD": "SVD_Recommendations.xls"
}


# ==========================================
# 4. PREPARE BOOK DATA
# ==========================================

if not books.empty:

    books["Book-Title"] = (
        books["Book-Title"].fillna("Unknown Title")
    )

    books["Book-Author"] = (
        books["Book-Author"].fillna("Unknown Author")
    )

    if "Image-URL-M" not in books.columns:
        books["Image-URL-M"] = ""

    books["Image-URL-M"] = (
        books["Image-URL-M"].fillna("")
    )


# ==========================================
# 5. NAVIGATION
# ==========================================

col1, col2 = st.columns([2, 3])

with col1:

    st.markdown(
        '<div class="nav-title">📚 Bookly</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="nav-subtitle">DISCOVER. EXPLORE. READ.</div>',
        unsafe_allow_html=True
    )

with col2:

    page = st.radio(
        "Navigation",
        [
            "Home",
            "Explore Books",
            "Recommendations",
            "About"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

st.divider()


# ==========================================
# 6. REUSABLE BOOK DISPLAY
# ==========================================

def display_books(data, limit=24, columns_per_row=4):

    if data.empty:

        st.info("No books found.")

        return

    display_data = data.head(limit)

    for start in range(0, len(display_data), columns_per_row):

        cols = st.columns(columns_per_row)

        current_batch = display_data.iloc[
            start:start + columns_per_row
        ]

        for col, (_, book) in zip(
            cols, current_batch.iterrows()
        ):

            with col:

                image = book.get("Image-URL-M", "")

                if (
                    pd.notna(image)
                    and str(image).strip().startswith("http")
                ):

                    st.image(
                        str(image),
                        width=145
                    )

                else:

                    st.markdown("### 📖")

                st.markdown(
                    f'<div class="book-title">{book["Book-Title"]}</div>',
                    unsafe_allow_html=True
                )

                st.markdown(
                    f'<div class="book-author">{book["Book-Author"]}</div>',
                    unsafe_allow_html=True
                )

                st.write("")


# ==========================================
# 7. HOME PAGE
# ==========================================

if page == "Home":

    st.markdown("""
    <div class="hero">
        <h1>Find Your Next Favourite Book.</h1>
        <p>
        Discover amazing stories, explore new authors
        and find books you'll love.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-title">Find Your Book</div>',
        unsafe_allow_html=True
    )

    search = st.text_input(
        "Search books",
        placeholder="🔍 Search by book title or author..."
    )

    if not books.empty:

        filtered = books.copy()

        if search.strip():

            title_match = filtered["Book-Title"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )

            author_match = filtered["Book-Author"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )

            filtered = filtered[
                title_match | author_match
            ]

        st.caption(
            f"{len(filtered):,} books available"
        )

        st.markdown(
            '<div class="section-title">Discover Books</div>',
            unsafe_allow_html=True
        )

        display_limit = st.selectbox(
            "Books to display",
            [24, 36, 48, 60],
            index=0
        )

        display_books(
            filtered,
            limit=display_limit
        )

    else:

        st.error("Books.csv could not be loaded.")


# ==========================================
# 8. EXPLORE BOOKS PAGE
# ==========================================

elif page == "Explore Books":

    st.markdown(
        '<div class="section-title">Explore Our Collection</div>',
        unsafe_allow_html=True
    )

    if not books.empty:

        search = st.text_input(
            "Search our collection",
            placeholder="Enter book title or author..."
        )

        filtered = books.copy()

        if search.strip():

            mask = (
                filtered["Book-Title"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
                |
                filtered["Book-Author"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
            )

            filtered = filtered[mask]

        st.write(
            f"Found {len(filtered):,} books"
        )

        display_limit = st.selectbox(
            "Show books",
            [24, 48, 72, 100],
            index=1
        )

        display_books(
            filtered,
            limit=display_limit
        )

    else:

        st.warning("Book dataset is not available.")


# ==========================================
# 9. RECOMMENDATIONS PAGE
# ==========================================

elif page == "Recommendations":

    st.markdown(
        '<div class="section-title">Book Recommendations</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Explore recommendations generated using "
        "different Machine Learning techniques."
    )

    selected_model = st.selectbox(
        "Select Recommendation Model",
        list(model_files.keys())
    )

    if st.button("View Recommendations"):

        filename = model_files[selected_model]

        recommendations = load_file(filename)

        if not recommendations.empty:

            st.success(
                f"{selected_model} results loaded successfully!"
            )

            st.dataframe(
                recommendations.head(50),
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download Recommendations",
                data=recommendations.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name=f"{selected_model}_recommendations.csv",
                mime="text/csv"
            )

        else:

            st.error(
                f"Unable to load {filename}. "
                "Please check the file."
            )


# ==========================================
# 10. ABOUT PAGE
# ==========================================

elif page == "About":

    st.markdown(
        '<div class="section-title">About Bookly</div>',
        unsafe_allow_html=True
    )

    st.write("""
    Bookly is a Machine Learning-based Book Recommendation System
    developed to help readers discover books through different
    recommendation techniques.

    The project explores five approaches:
    """)

    st.markdown("""
    **1. Popularity-Based Recommendation**

    Recommends books based on popularity and ratings.

    **2. Content-Based Recommendation**

    Finds books with similar content and metadata.

    **3. Item-Based Collaborative Filtering**

    Recommends books based on similarities between books.

    **4. User-Based Collaborative Filtering**

    Recommends books using preferences of similar users.

    **5. SVD Matrix Factorization**

    Identifies hidden relationships between users and books.
    """)

    st.info(
        "Project 726 | Book Recommendation System | AI & Machine Learning"
    )


# ==========================================
# 11. FOOTER
# ==========================================

st.divider()

st.markdown("""
<div class="footer">
    Made with ❤️ | Bookly - Book Recommendation System
    <br>
    Project 726
</div>
""", unsafe_allow_html=True)
