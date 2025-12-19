import asyncio
import tornado.ioloop
import tornado.web
import tornado.escape
import bcrypt
from db import DatabaseConf
from pymongo import AsyncMongoClient
from datetime import datetime
from bson.objectid import ObjectId

COOKIE_SECRET = "ron"

client = AsyncMongoClient("mongodb://localhost:27017")
db = client["messages_db"]
db_interface = DatabaseConf(db)


class BaseHandler(tornado.web.RequestHandler):

    def GetUser(self):
        bLog = self.get_secure_cookie("user")
        if not bLog:
            return None
        return tornado.escape.json_decode(bLog)

    def write_json(self, data, status=200):
        self.set_status(status)
        self.set_header("Content-Type", "application/json")
        self.finish(tornado.escape.json_encode(data))

    def require_auth(self):
        user = self.GetUser()
        if not user:
            self.write_json({"error": "Non autenticato"}, 401)
            return None
        return user


class AuthHandler(BaseHandler):
    async def get(self, action):
        if action in ["register", "login"]:
            self.redirect(f"/static/{action}.html")
        else:
            self.write_json({"error": "Not found"}, 404)

    async def post(self, action):
        body = tornado.escape.json_decode(self.request.body or b"{}")
        email = body.get("email", "").strip()
        password = body.get("password", "")

        if action == "register":
            if not email or not password:
                return self.write_json({"error": "Email e password obbligatorie"}, 400)

            if await db_interface.GetUserByEmail(email):
                return self.write_json({"error": "Utente già registrato"}, 400)

            hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
            await db_interface.SetUser(email, hashed)
            return self.write_json({"message": "Registrazione completata"}, 201)

        if action == "login":
            user = await db_interface.GetUserByEmail(email)
            if not user or not bcrypt.checkpw(password.encode(), user["password"]):
                return self.write_json({"error": "Credenziali errate"}, 401)

            user_data = {
                "id": str(user["_id"]),
                "email": user["email"]
            }

            self.set_secure_cookie("user", tornado.escape.json_encode(user_data))
            return self.write_json({"message": "Login effettuato", "user": user_data})

        if action == "logout":
            self.clear_cookie("user")
            return self.write_json({"message": "Logout effettuato"})

        self.write_json({"error": "Azione non valida"}, 404)


class MessagesHandler(BaseHandler):
    """GET: recupera tutti i messaggi | POST: pubblica nuovo messaggio"""

    async def get(self):
        user = self.require_auth()
        if not user:
            return

        # Recupera tutti i messaggi ordinati per timestamp (più recenti primo)
        messages = await db_interface.GetAllMessages()

        items = [{
            "id": str(m["_id"]),
            "text": m["text"],
            "author": m["author"],
            "timestamp": m["timestamp"].isoformat() if isinstance(m["timestamp"], datetime) else m["timestamp"],
        } for m in messages]

        self.write_json({"items": items})

    async def post(self):
        user = self.require_auth()
        if not user:
            return

        body = tornado.escape.json_decode(self.request.body or b"{}")
        text = body.get("text", "").strip()

        if not text:
            return self.write_json({"error": "Testo obbligatorio"}, 400)

        if len(text) > 500:
            return self.write_json({"error": "Messaggio troppo lungo (max 500)"}, 400)

        # Inserisci messaggio
        result = await db_interface.CreateMessage(user["email"], text)
        self.write_json({"id": str(result.inserted_id)}, 201)


class MessageDetailHandler(BaseHandler):
    """DELETE: elimina un messaggio (solo il proprietario)"""

    async def delete(self, message_id):
        user = self.require_auth()
        if not user:
            return

        # Recupera il messaggio
        message = await db_interface.GetMessageById(message_id)

        if not message:
            return self.write_json({"error": "Messaggio non trovato"}, 404)

        # Verifica che sia il proprietario
        if message["author"] != user["email"]:
            return self.write_json({"error": "Puoi eliminare solo i tuoi messaggi"}, 403)

        # Elimina
        await db_interface.DeleteMessage(message_id)
        self.write_json({"message": "Messaggio eliminato"})


def make_app():
    return tornado.web.Application(
        [
            (r"/auth/(register|login|logout)", AuthHandler),
            (r"/messages", MessagesHandler),
            (r"/messages/([a-f0-9]{24})", MessageDetailHandler),
            (r"/", tornado.web.RedirectHandler, {"url": "/static/login.html"}),
        ],
        static_path="static",
        cookie_secret=COOKIE_SECRET,
        debug=True,
        autoreload=True,
    )


async def main():
    app = make_app()
    app.listen(8888)
    print(f"Server avviato su http://localhost:8888")
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer spento.")
