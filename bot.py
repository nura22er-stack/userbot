import telebot
from telebot import types 
import sqlite3
TOKEN = '8119130017:AAEaGRcmLx42ZFsVWNpzTdCm0AKWTwUds6I'
bot = telebot.TeleBot(TOKEN)
DB_NAME = 'kino_bot.db' 

def init_db():
    """Ma'lumotlar bazasiga ulanadi va kinolar jadvalini yaratadi."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kinolar (
            id INTEGER PRIMARY KEY,
            kalit_soz TEXT UNIQUE,
            nomi TEXT,
            yil INTEGER,
            file_id TEXT,
            qidiruv_soni INTEGER DEFAULT 0  -- Statistika uchun ustun
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@bot.message_handler(content_types=['video', 'document', 'photo'])
def get_file_id_handler(message):
    if message.video:
        file_id = message.video.file_id
        bot.send_message(message.chat.id, f"VIDEO FILE ID:\n\n{file_id}", parse_mode='Markdown')
        return
    elif message.document:
        file_id = message.document.file_id
        bot.send_message(message.chat.id, f"DOCUMENT FILE ID:\n\n{file_id}", parse_mode='Markdown')
        return

@bot.message_handler(commands=['add'])
def add_movie_db(message):
    try:
        data = message.text.split(' ', 1)[1]
        kalit_soz, nomi, yil, file_id = data.split('|')
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO kinolar (kalit_soz, nomi, yil, file_id) 
            VALUES (?, ?, ?, ?)
        ''', (kalit_soz.lower().strip(), nomi.strip(), int(yil.strip()), file_id.strip()))
        
        conn.commit()
        conn.close()
        
        bot.reply_to(message, f"✅ Video dars muvaffaqiyatli qo'shildi:\n{nomi}")
        
    except IndexError:
        bot.reply_to(message, "❗️ Xato: Format noto'g'ri. Namuna:\n/add titanik|Titanik|1997|BAACAgIAAxk...")
    except Exception as e:
        bot.reply_to(message, f"❗️ Xato yuz berdi. Tekshiring. ({e})")

@bot.message_handler(commands=['top'])
def show_top_movies(message):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('SELECT nomi, qidiruv_soni FROM kinolar ORDER BY qidiruv_soni DESC LIMIT 10')
    top_list = cursor.fetchall()
    conn.close()
    
    response = "🏆 TOP 10 Eng Ko'p Qidirilgan darsliklar:\n\n"
    
    if top_list:
        for i, (nomi, soni) in enumerate(top_list):
            response += f"{i+1}. {nomi} (Qidiruvlar: {soni})\n"
    else:
        response += "Statistika hali mavjud emas."
        
    bot.send_message(message.chat.id, response, parse_mode='Markdown')


@bot.message_handler(commands=['start', 'hello'])
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    itembtn = types.KeyboardButton('💻 Darslik Qidirish')
    markup.add(itembtn)

    msg = "Salom! Men sizga darsliklar topishda yordam beraman.\n\n📋 darsliklar ro`yxati:\n"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT nomi, yil FROM kinolar ORDER BY yil ASC")
    movies = cursor.fetchall()
    conn.close()

    if movies:
        for i, (nomi, yil) in enumerate(movies, start=1):
            msg += f"{i}. {nomi} ({yil})\n"
    else:
        msg += "❗️ Hozircha darsliklar bazada yo'q."

    bot.send_message(message.chat.id, msg, reply_markup=markup)

@bot.inline_handler(lambda query: len(query.query) > 2) 
def query_text(inline_query):
    text = inline_query.query.lower().strip()
    results = []

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    search_query = f"%{text}%"
    
    cursor.execute('''
        SELECT nomi, yil, file_id FROM kinolar 
        WHERE kalit_soz LIKE ? OR nomi LIKE ? 
        LIMIT 5
    ''', (search_query, search_query))
    
    db_results = cursor.fetchall()
    conn.close()
    
    for i, row in enumerate(db_results):
        nomi, yil, file_id = row
        
        r = types.InlineQueryResultVideo(
            id=str(i), 
            video_file_id=file_id,
            mime_type='video/mp4', 
            title=f"💻 {nomi} ({yil})",
            caption=f"Darslik: {nomi} ({yil})",
            input_message_content=types.InputTextMessageContent(f"🎬 Siz so'ragan darslik:\n{nomi} ({yil})", parse_mode='Markdown')
        )
        results.append(r)

    try:
        bot.answer_inline_query(inline_query.id, results)
    except Exception:
        pass

@bot.message_handler(func=lambda m: True)
def search_movie(message):
    user_text = message.text.lower().strip()
    
    if user_text == '💻 darslik qidirish':
        bot.send_message(message.chat.id, "Qidirmoqchi bo'lgan darslikni ko`dini kiriting:")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    search_query = f"%{user_text}%"
    
    cursor.execute('''
        SELECT nomi, yil, file_id 
        FROM kinolar 
        WHERE kalit_soz LIKE ? OR nomi LIKE ?
    ''', (search_query, search_query))
    
    result = cursor.fetchone()
    
    found = False
    
    if result:
        found = True
        nomi, yil, file_id = result
    
        cursor.execute('UPDATE kinolar SET qidiruv_soni = qidiruv_soni + 1 WHERE nomi = ?', (nomi,))
        conn.commit()
        
        bot.send_video(
            message.chat.id, 
            video=file_id, 
            caption=f"🎥 {nomi} ({yil})", 
            parse_mode='Markdown'
        )
            
    conn.close()
    if not found:
        bot.send_message(message.chat.id, "Kechirasiz, bunday darslik topilmadi. Boshqa ko`d bilan qidirib ko'ring.")

print("Bot ishga tushdi...")
try:
    bot.polling(none_stop=True) 
except Exception as e:
    print(f"Bot ishlamay qoldi. Xatolik: {e}")

    
