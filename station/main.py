"""VISIOCAISSE, station caisse - par Reda OUZIDANE. Une seule commande démarre tout : python main.py"""
import os, sys, threading, time, webbrowser

if __name__ == "__main__":
    from base import CONFIG, station_allumee
    adresse = f"http://localhost:{CONFIG['port']}"
    if station_allumee():
        sys.exit(f"Le port {CONFIG['port']} est déjà utilisé. Si la station tourne déjà : {adresse}")
    import uvicorn
    from serveur import app, fermer, OUVERTURE
    print(f"{CONFIG['nom']}\nStation : {adresse}\nGrand écran : {adresse}/ecran\nLumière (écran LG, puis F11) : {adresse}/lumiere\nArrêter : Ctrl + C", flush=True)
    s = uvicorn.Server(uvicorn.Config(app, host=CONFIG["adresse_ecoute"], port=CONFIG["port"], log_level="warning"))
    if "--sans-navigateur" not in sys.argv:
        threading.Timer(2, webbrowser.open, (adresse,)).start()
    if "--lanceur" in sys.argv:  # VisioCaisse.exe tient l'autre bout de ce tuyau : quand il le ferme, la station s'arrête proprement
        def attendre():
            sys.stdin.read(); s.should_exit = True; time.sleep(9); os._exit(0)
        threading.Thread(target=attendre, daemon=True).start()
    OUVERTURE.lancer()
    import photos; threading.Timer(1, photos.preparer).start()
    try: s.run()
    except KeyboardInterrupt: pass
    fermer()
    os._exit(0 if s.started else 3)  # tout est écrit : ne pas attendre une caméra qui ne répond plus
