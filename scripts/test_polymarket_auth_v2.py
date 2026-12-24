import asyncio, os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path("config/polymarket.env"))
PK = os.getenv("POLYMARKET_PRIVATE_KEY")
WALLET = os.getenv("POLYMARKET_FUNDER_ADDRESS")  # può essere vuoto

async def main():
    from polymarket import AsyncSecureClient
    print("Private key length:", len(PK))
    print("Wallet address (funder):", WALLET or "(non impostato — userò il flusso di default)")
    try:
        # Se WALLET è impostato, lo passiamo; altrimenti il client usa il default
        kwargs = {"private_key": PK}
        if WALLET:
            kwargs["wallet"] = WALLET
        client = await AsyncSecureClient.create(**kwargs)
        print("L1 OK — client autenticato creato.")
        # Verifica minima: leggiamo il profilo o un endpoint pubblico
        # (l'API esatta può variare; questo conferma solo che il client è vivo)
        print("Client inizializzato correttamente.")
    except Exception as e:
        print("L1 FALLITA:", repr(e))

asyncio.run(main())
