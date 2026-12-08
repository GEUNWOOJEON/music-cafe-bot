import streamlit as st
from sqlalchemy import text

st.set_page_config(
    page_title="Melody Brew - Music Cafe",
    page_icon="☕",
    layout="centered"
)

#SQL connect
conn = st.connection("cafe_db", type="sql")
# Create table
with conn.session as s:
    s.execute(text("""
        CREATE TABLE IF NOT EXISTS cafe_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            orders TEXT,
            total_price INTEGER,
            songs TEXT
        );
    """))
    s.commit()




st.title("Music Cafe Chatbot")
st.write("Order 1 menu item and get 2 live song requests!")

# Menu lists
menu_names = ["americano", "latte", "tea", "cake"]
menu_prices = [4, 5, 4, 6]

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        ["assistant", "Welcome to our Music Cafe! For every 1 item you order, you can request 2 songs. What is your name?"]
    ]
    st.session_state.step = 0
    st.session_state.name = ""
    st.session_state.orders = []
    st.session_state.total = 0
    st.session_state.songs = []
    st.session_state.songs_left = 0


st.sidebar.header("Menu")
for i in range(len(menu_names)):
    st.sidebar.write("- " + menu_names[i] + " : $" + str(menu_prices[i]))

st.sidebar.header("Your Current Order")
for item in st.session_state.orders:
    st.sidebar.write("- " + item)
st.sidebar.write("Total: $" + str(st.session_state.total))

st.sidebar.header("Your Song Requests")
for song in st.session_state.songs:
    st.sidebar.write("- " + song)

# Query and display saved orders from SQL database
st.sidebar.divider()
st.sidebar.header("Past Orders (Database)")
saved_orders = conn.query("SELECT customer_name, orders, total_price, songs FROM cafe_orders;", ttl=0)
st.sidebar.dataframe(saved_orders)


for msg in st.session_state.messages:
    with st.chat_message(msg[0]):
        st.write(msg[1])


user_input = st.chat_input("Type here...")

if user_input:
    st.session_state.messages.append(["user", user_input])
    text_input = user_input.lower()
    reply = ""


    if st.session_state.step == 0:
        st.session_state.name = user_input
        st.session_state.step = 1
        reply = "Hello " + st.session_state.name + "! What would you like to order? (americano, latte, tea, cake)"


    elif st.session_state.step == 1:
        found = False
        for i in range(len(menu_names)):
            if menu_names[i] in text_input:
                st.session_state.orders.append(menu_names[i])
                st.session_state.total = st.session_state.total + menu_prices[i]
                st.session_state.songs_left = st.session_state.songs_left + 2
                found = True
                st.session_state.step = 2
                reply = "Added " + menu_names[i] + "! You now have " + str(st.session_state.songs_left) + " song requests. Do you want to order more? (yes / no)"
                break

        if found == False:
            reply = "Sorry, we don't have that. Please choose from: americano, latte, tea, cake."


    elif st.session_state.step == 2:
        if "yes" in text_input:
            st.session_state.step = 1
            reply = "What else would you like to order? (americano, latte, tea, cake)"
        elif "no" in text_input:
            st.session_state.step = 3
            reply = "Great! You can request " + str(st.session_state.songs_left) + " songs. Please tell me your song #1:"
        else:
            reply = "Please answer with yes or no."


    elif st.session_state.step == 3:
        st.session_state.songs.append(user_input)
        st.session_state.songs_left = st.session_state.songs_left - 1

        if st.session_state.songs_left > 0:
            next_num = len(st.session_state.songs) + 1
            reply = "Got it! Please tell me your song #" + str(next_num) + " (" + str(st.session_state.songs_left) + " left):"
        else:
            orders_text = ", ".join(st.session_state.orders)
            songs_text = ", ".join(st.session_state.songs)

            with conn.session as s:
                s.execute(
                    text("INSERT INTO cafe_orders (customer_name, orders, total_price, songs) VALUES (:name, :orders, :total, :songs);"),
                    params={
                        "name": st.session_state.name,
                        "orders": orders_text,
                        "total": st.session_state.total,
                        "songs": songs_text
                    }
                )
                s.commit()

            st.session_state.step = 4
            reply = "All done, " + st.session_state.name + "! Your order has been saved to our database. Total price is $" + str(st.session_state.total) + ". Enjoy your drinks and live music!"


    else:
        reply = "Your order is already finished! Please refresh the page to start a new order."

    st.session_state.messages.append(["assistant", reply])
    st.rerun()
