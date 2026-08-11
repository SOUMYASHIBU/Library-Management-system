import streamlit as st
from collections import deque
from datetime import datetime, timedelta
import pandas as pd

# ========================================
# LIBRARY CLASS (Modified for Streamlit)
# ========================================

class Library:
    def __init__(self):
        self.books = []
        self.book_index = {}
        self.genres = set()
        self.user_books = {}
        self.action_history = []
        self.reservation_queue = {}
        self.recently_viewed = None
        self.library_info = ("City Library", "Mumbai", "9AM-9PM")

    # ========== BOOK MANAGEMENT ==========

    def add_book(self, book_id, title, author, genre, copies=1):
        book = {
            "id": book_id,
            "title": title,
            "author": author,
            "genre": genre,
            "total_copies": copies,
            "available_copies": copies,
            "borrowed_by": []
        }

        self.books.append(book)
        self.book_index[book_id] = book
        self.genres.add(genre)
        self.reservation_queue[book_id] = deque()
        self.action_history.append(("add_book", book_id))

        return f"✅ Added: {title} ({genre})"

    def remove_book(self, book_id):
        if book_id in self.book_index:
            book = self.book_index[book_id]
            self.books.remove(book)
            del self.book_index[book_id]
            self.action_history.append(("remove_book", book))
            return f"🗑️ Removed: {book['title']}"
        return "❌ Book not found"

    def search_books_by_genre(self, genre):
        if genre not in self.genres:
            return []
        return [book for book in self.books if book["genre"] == genre]

    def get_all_books_df(self):
        """Return books as DataFrame for display"""
        if not self.books:
            return pd.DataFrame()

        books_data = []
        for book in self.books:
            books_data.append({
                "ID": book["id"],
                "Title": book["title"],
                "Author": book["author"],
                "Genre": book["genre"],
                "Available": f"{book['available_copies']}/{book['total_copies']}"
            })
        return pd.DataFrame(books_data)

    # ========== USER MANAGEMENT ==========

    def register_user(self, user_id, name):
        if user_id not in self.user_books:
            self.user_books[user_id] = {
                "name": name,
                "borrowed": [],
                "history": []
            }
            return f"✅ User registered: {name}"
        return "❌ User already exists"

    def get_all_users(self):
        return list(self.user_books.keys())

    # ========== BORROW/RETURN ==========

    def borrow_book(self, user_id, book_id):
        if user_id not in self.user_books:
            return "❌ User not registered"

        if book_id not in self.book_index:
            return "❌ Book not found"

        book = self.book_index[book_id]

        if book["available_copies"] > 0:
            book["available_copies"] -= 1
            book["borrowed_by"].append(user_id)

            self.user_books[user_id]["borrowed"].append({
                "book_id": book_id,
                "title": book["title"],
                "borrow_date": datetime.now(),
                "due_date": datetime.now() + timedelta(days=14)
            })

            return f"✅ {self.user_books[user_id]['name']} borrowed '{book['title']}'"
        else:
            self.reservation_queue[book_id].append(user_id)
            pos = len(self.reservation_queue[book_id])
            return f"📌 Book unavailable. Added to queue (Position: {pos})"

    def return_book(self, user_id, book_id):
        if user_id not in self.user_books:
            return "❌ User not registered"

        user = self.user_books[user_id]
        book = self.book_index.get(book_id)

        if not book:
            return "❌ Book not found"

        borrowed_record = None
        for record in user["borrowed"]:
            if record["book_id"] == book_id:
                borrowed_record = record
                break

        if borrowed_record:
            user["borrowed"].remove(borrowed_record)
            user["history"].append(borrowed_record)
            book["borrowed_by"].remove(user_id)
            book["available_copies"] += 1

            msg = f"✅ Returned: {book['title']}"

            if self.reservation_queue[book_id]:
                next_user = self.reservation_queue[book_id].popleft()
                msg += f"\n📢 Notified next user: User #{next_user}"

            return msg
        return "❌ This book was not borrowed by this user"

    def get_user_books_df(self, user_id):
        """Get borrowed books for a user as DataFrame"""
        if user_id not in self.user_books:
            return pd.DataFrame()

        user = self.user_books[user_id]

        if not user["borrowed"]:
            return pd.DataFrame()

        borrowed_data = []
        for record in user["borrowed"]:
            days_left = (record["due_date"] - datetime.now()).days
            borrowed_data.append({
                "Title": record["title"],
                "Borrowed On": record["borrow_date"].strftime("%Y-%m-%d"),
                "Due Date": record["due_date"].strftime("%Y-%m-%d"),
                "Days Left": days_left
            })

        return pd.DataFrame(borrowed_data)

    # ========== UNDO FEATURE ==========

    def undo_last_action(self):
        if not self.action_history:
            return "❌ Nothing to undo"

        action, data = self.action_history.pop()

        if action == "add_book":
            msg = self.remove_book(data)
            return f"⏪ Undid: Add book #{data}"

        elif action == "remove_book":
            book = data
            self.books.append(book)
            self.book_index[book["id"]] = book
            return f"⏪ Undid: Remove '{book['title']}'"

    # ========== RECENTLY VIEWED ==========

    class ViewNode:
        def __init__(self, book_id):
            self.book_id = book_id
            self.next = None

    def view_book(self, book_id):
        if book_id not in self.book_index:
            return None

        book = self.book_index[book_id]

        # Add to recently viewed
        new_node = self.ViewNode(book_id)
        new_node.next = self.recently_viewed
        self.recently_viewed = new_node

        return book

    def get_recently_viewed(self):
        """Get recently viewed books as list"""
        recent = []
        current = self.recently_viewed
        count = 0

        while current and count < 5:
            book = self.book_index[current.book_id]
            recent.append(book["title"])
            current = current.next
            count += 1

        return recent

    # ========== ANALYTICS ==========

    def get_stats(self):
        name, location, hours = self.library_info

        total_copies = sum(book["total_copies"] for book in self.books)
        available_copies = sum(book["available_copies"] for book in self.books)

        return {
            "Library Name": name,
            "Location": location,
            "Hours": hours,
            "Total Books": len(self.books),
            "Total Genres": len(self.genres),
            "Registered Users": len(self.user_books),
            "Total Copies": total_copies,
            "Available Copies": available_copies
        }

    def get_most_borrowed_books(self):
        sorted_books = sorted(
            self.books,
            key=lambda b: b["total_copies"] - b["available_copies"],
            reverse=True
        )

        top_books = []
        for book in sorted_books[:5]:
            borrowed = book["total_copies"] - book["available_copies"]
            top_books.append({
                "Title": book["title"],
                "Author": book["author"],
                "Times Borrowed": borrowed
            })

        return pd.DataFrame(top_books)


# ========================================
# INITIALIZE SESSION STATE
# ========================================

if 'library' not in st.session_state:
    st.session_state.library = Library()

    # Add sample data
    lib = st.session_state.library
    lib.add_book(1, "Python Crash Course", "Eric Matthes", "Programming", 3)
    lib.add_book(2, "Clean Code", "Robert Martin", "Programming", 2)
    lib.add_book(3, "The Alchemist", "Paulo Coelho", "Fiction", 4)
    lib.add_book(4, "Atomic Habits", "James Clear", "Self-Help", 2)
    lib.add_book(5, "Sapiens", "Yuval Harari", "History", 3)

    lib.register_user(101, "John Doe")
    lib.register_user(102, "Sara Smith")
    lib.register_user(103, "Mike Johnson")


library = st.session_state.library


# ========================================
# STREAMLIT UI
# ========================================

st.set_page_config(page_title="Library Management System", page_icon="📚", layout="wide")

st.title("🏛️ Library Management System")
st.markdown("---")

# ========== SIDEBAR MENU ==========

menu = st.sidebar.selectbox(
    "📋 Menu",
    ["🏠 Home", "📚 Books", "👥 Users", "📖 Borrow/Return", "📊 Analytics", "⚙️ Admin"]
)


# ========================================
# 🏠 HOME PAGE
# ========================================

if menu == "🏠 Home":
    col1, col2, col3 = st.columns(3)

    stats = library.get_stats()

    with col1:
        st.metric("📚 Total Books", stats["Total Books"])
        st.metric("👥 Registered Users", stats["Registered Users"])

    with col2:
        st.metric("🎭 Genres", stats["Total Genres"])
        st.metric("📍 Location", stats["Location"])

    with col3:
        st.metric("📦 Total Copies", stats["Total Copies"])
        st.metric("✅ Available", stats["Available Copies"])

    st.markdown("---")

    st.subheader("👁️ Recently Viewed Books")
    recent = library.get_recently_viewed()
    if recent:
        for i, title in enumerate(recent, 1):
            st.write(f"{i}. {title}")
    else:
        st.info("No books viewed yet")


# ========================================
# 📚 BOOKS PAGE
# ========================================

elif menu == "📚 Books":
    tab1, tab2, tab3 = st.tabs(["📖 All Books", "🔍 Search", "👀 View Book"])

    with tab1:
        st.subheader("📚 All Books")
        df = library.get_all_books_df()
        if not df.empty:
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No books available")

    with tab2:
        st.subheader("🔍 Search by Genre")

        if library.genres:
            selected_genre = st.selectbox("Select Genre", sorted(library.genres))

            if st.button("Search"):
                results = library.search_books_by_genre(selected_genre)
                if results:
                    for book in results:
                        st.write(f"**{book['title']}** by {book['author']} - Available: {book['available_copies']}/{book['total_copies']}")
                else:
                    st.warning("No books found")
        else:
            st.info("No genres available")

    with tab3:
        st.subheader("👀 View Book Details")

        book_ids = [book["id"] for book in library.books]
        if book_ids:
            selected_id = st.selectbox("Select Book ID", book_ids)

            if st.button("View Details"):
                book = library.view_book(selected_id)
                if book:
                    st.success(f"**{book['title']}** by {book['author']}")
                    st.write(f"📖 Genre: {book['genre']}")
                    st.write(f"📦 Available: {book['available_copies']}/{book['total_copies']}")
                else:
                    st.error("Book not found")


# ========================================
# 👥 USERS PAGE
# ========================================

elif menu == "👥 Users":
    tab1, tab2 = st.tabs(["📝 Register User", "👥 View Users"])

    with tab1:
        st.subheader("📝 Register New User")

        user_id = st.number_input("User ID", min_value=1, step=1)
        user_name = st.text_input("User Name")

        if st.button("Register"):
            if user_name:
                msg = library.register_user(user_id, user_name)
                if "✅" in msg:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("Please enter user name")

    with tab2:
        st.subheader("👥 Registered Users")

        if library.user_books:
            for user_id, data in library.user_books.items():
                borrowed_count = len(data["borrowed"])
                st.write(f"**User #{user_id}**: {data['name']} - Borrowed: {borrowed_count} books")
        else:
            st.info("No users registered")


# ========================================
# 📖 BORROW/RETURN PAGE
# ========================================

elif menu == "📖 Borrow/Return":
    tab1, tab2, tab3 = st.tabs(["📥 Borrow Book", "📤 Return Book", "📋 My Books"])

    with tab1:
        st.subheader("📥 Borrow Book")

        col1, col2 = st.columns(2)

        with col1:
            user_ids = library.get_all_users()
            if user_ids:
                user_id = st.selectbox("Select User ID", user_ids)
            else:
                st.warning("No users registered")
                user_id = None

        with col2:
            book_ids = [book["id"] for book in library.books]
            if book_ids:
                book_id = st.selectbox("Select Book ID", book_ids)
            else:
                st.warning("No books available")
                book_id = None

        if st.button("Borrow") and user_id and book_id:
            msg = library.borrow_book(user_id, book_id)
            if "✅" in msg:
                st.success(msg)
            elif "📌" in msg:
                st.warning(msg)
            else:
                st.error(msg)

    with tab2:
        st.subheader("📤 Return Book")

        col1, col2 = st.columns(2)

        with col1:
            user_ids = library.get_all_users()
            if user_ids:
                user_id_return = st.selectbox("Select User ID", user_ids, key="return_user")
            else:
                st.warning("No users registered")
                user_id_return = None

        with col2:
            book_ids = [book["id"] for book in library.books]
            if book_ids:
                book_id_return = st.selectbox("Select Book ID", book_ids, key="return_book")
            else:
                st.warning("No books available")
                book_id_return = None

        if st.button("Return") and user_id_return and book_id_return:
            msg = library.return_book(user_id_return, book_id_return)
            if "✅" in msg:
                st.success(msg)
            else:
                st.error(msg)

    with tab3:
        st.subheader("📋 My Borrowed Books")

        user_ids = library.get_all_users()
        if user_ids:
            selected_user = st.selectbox("Select User", user_ids, key="view_user")

            df = library.get_user_books_df(selected_user)
            if not df.empty:
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No books borrowed")
        else:
            st.warning("No users registered")


# ========================================
# 📊 ANALYTICS PAGE
# ========================================

elif menu == "📊 Analytics":
    st.subheader("📊 Library Statistics")

    stats = library.get_stats()

    col1, col2 = st.columns(2)

    with col1:
        st.metric("📚 Total Books", stats["Total Books"])
        st.metric("📦 Total Copies", stats["Total Copies"])
        st.metric("✅ Available Copies", stats["Available Copies"])

    with col2:
        st.metric("🎭 Total Genres", stats["Total Genres"])
        st.metric("👥 Registered Users", stats["Registered Users"])
        st.write(f"**📍 Location:** {stats['Location']}")
        st.write(f"**🕐 Hours:** {stats['Hours']}")

    st.markdown("---")

    st.subheader("🔥 Most Borrowed Books")
    df = library.get_most_borrowed_books()
    if not df.empty:
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No borrowing history yet")

    st.markdown("---")

    st.subheader("🎭 Available Genres")
    if library.genres:
        st.write(", ".join(sorted(library.genres)))
    else:
        st.info("No genres available")


# ========================================
# ⚙️ ADMIN PAGE
# ========================================

elif menu == "⚙️ Admin":
    tab1, tab2, tab3 = st.tabs(["➕ Add Book", "🗑️ Remove Book", "⏪ Undo"])

    with tab1:
        st.subheader("➕ Add New Book")

        book_id = st.number_input("Book ID", min_value=1, step=1, key="add_id")
        title = st.text_input("Title")
        author = st.text_input("Author")
        genre = st.text_input("Genre")
        copies = st.number_input("Number of Copies", min_value=1, step=1, value=1)

        if st.button("Add Book"):
            if title and author and genre:
                msg = library.add_book(book_id, title, author, genre, copies)
                st.success(msg)
            else:
                st.warning("Please fill all fields")

    with tab2:
        st.subheader("🗑️ Remove Book")

        book_ids = [book["id"] for book in library.books]
        if book_ids:
            remove_id = st.selectbox("Select Book ID to Remove", book_ids)

            if st.button("Remove Book", type="secondary"):
                msg = library.remove_book(remove_id)
                if "🗑️" in msg:
                    st.success(msg)
                else:
                    st.error(msg)
        else:
            st.info("No books to remove")

    with tab3:
        st.subheader("⏪ Undo Last Action")

        if st.button("Undo"):
            msg = library.undo_last_action()
            if "⏪" in msg:
                st.success(msg)
            else:
                st.warning(msg)


# ========================================
# FOOTER
# ========================================

st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
        <p>🏛️ Library Management System | Built with Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True
)
