import view

def iniciar_programa():
    try:
        import pyi_splash
        pyi_splash.close()
    except ImportError:
        pass

    app = view.AppPontosRobo()
    app.mainloop()

if __name__ == "__main__":
    iniciar_programa()