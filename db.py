from datetime import datetime

from bson import ObjectId


class DatabaseConf:
    def __init__(self, db):
        self.utenti = db["utenti"]
        self.messages = db["messagges"]

    async def GetUserByEmail(self, strEmail: str):
        return await self.utenti.find_one({"email": strEmail})

    async def SetUser(self, strEmail: str, crypt_psw: bytes):
        return await self.utenti.insert_one({
            "email": strEmail,
            "password": crypt_psw
        })
    async def GetAllMessages(self):
        cursor = self.messages.find({}).sort("timestamp", -1)
        return await cursor.to_list(length=None)

    async def GetMessageById(self, message_id: str):
        return await self.messages.find_one({"_id": ObjectId(message_id)})

    async def CreateMessage(self, author: str, text: str):
        return await self.messages.insert_one({
            "text": text,
            "author": author,
            "timestamp": datetime.now()
        })

    async def DeleteMessage(self, message_id: str):
        return await self.messages.delete_one({"_id": ObjectId(message_id)})