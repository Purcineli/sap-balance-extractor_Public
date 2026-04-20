"""
Módulo de autenticação: login SSO e gerenciamento de storage state
"""
import os
import time
import configparser
from pathlib import Path
from playwright.sync_api import sync_playwright, expect, Error as PlaywrightError
from utils import get_auth_path


def _get_sap_url():
    """Reads SAP base URL from config.ini"""
    config = configparser.ConfigParser()
    config_path = Path(__file__).parent / "config.ini"
    if not config_path.exists():
        raise FileNotFoundError(
            "config.ini not found. Copy config.ini.template to config.ini and fill in your values."
        )
    config.read(config_path)
    base_url = config.get("sap", "base_url").rstrip("/")
    return f"{base_url}/sap/bc/ui2/flp/FioriLaunchpad.html#Shell-home"


def auth_login_exists():
    """Verifica se o arquivo de storage state existe"""
    auth_path = get_auth_path()
    return os.path.exists(auth_path)


def login_with_mfa(browser_context):
    """
    Executa fluxo de login via Microsoft SSO com MFA.

    Args:
        browser_context: contexto do Playwright

    Returns:
        bool: True se login bem-sucedido
    """
    sap_url = _get_sap_url()
    page = browser_context.new_page()
    try:
        print(f"[AUTH] Navegando para {sap_url}")
        page.goto(sap_url, wait_until='load', timeout=60000)

        # Step 1: Preencher e-mail
        print("[AUTH] Aguardando campo de e-mail...")
        page.wait_for_selector("#i0116", state="visible", timeout=30000)
        email = input("[MFA] Digite seu e-mail: ").strip()
        page.fill("#i0116", email)
        print(f"[AUTH] E-mail preenchido: {email}")

        # Step 2: Clicar Next
        print("[AUTH] Clicando em 'Next'...")
        page.click("#idSIButton9")

        # Step 3: Preencher senha
        print("[AUTH] Aguardando campo de senha...")
        page.wait_for_selector("#i0118", timeout=30000)
        password = input("[MFA] Digite sua senha: ").strip()
        page.fill("#i0118", password)
        print("[AUTH] Senha preenchida")

        # Step 4: Clicar Sign in
        print("[AUTH] Clicando em 'Sign in'...")
        page.click("#idSIButton9")

        # Step 5: MFA - exibir código e aguardar aprovação
        print("[AUTH] Aguardando MFA...")
        try:
            page.wait_for_selector("#idRichContext_DisplaySign", timeout=60000)
            mfa_code_element = page.query_selector("#idRichContext_DisplaySign")
            if mfa_code_element:
                mfa_code = mfa_code_element.text_content()
                print(f"\n[MFA] Código de autenticação: {mfa_code}")
                print("[MFA] Autorize no seu aplicativo de autenticador...")
        except Exception as e:
            print(f"[AUTH] Aviso: Código MFA não encontrado (pode estar implícito): {e}")

        # Aguardar aprovação MFA
        print("[AUTH] Aguardando aprovação MFA e possível tela de 'Yes' (até 90 segundos)...")
        start_time = time.time()
        max_wait = 90

        while time.time() - start_time < max_wait:
            try:
                if "FioriLaunchpad" in page.url:
                    print("[AUTH] Já redirecionado para Fiori!")
                    break

                try:
                    yes_button = page.query_selector("#idSIButton9")
                    if yes_button and yes_button.is_visible():
                        button_value = yes_button.get_attribute("value") or ""
                        button_text = yes_button.text_content() or ""

                        print(f"[AUTH] Botão encontrado: value='{button_value}', text='{button_text}'")

                        if any(x in button_value for x in ["Sim", "Yes", "Continuar", "Accept"]):
                            print(f"[AUTH] Clicando em '{button_value}'...")
                            yes_button.click()
                            print("[AUTH] Botão clicado, aguardando redirecionamento...")

                            try:
                                page.wait_for_url("**/FioriLaunchpad.html**", timeout=30000)
                                print("[AUTH] MFA aprovada! Redirecionamento confirmado.")
                                break
                            except:
                                if "FioriLaunchpad" in page.url or "sap" in page.url:
                                    print("[AUTH] Redirecionado com sucesso")
                                    break
                                raise
                except PlaywrightError:
                    pass

                page.wait_for_timeout(1000)

            except Exception as e:
                if "FioriLaunchpad" in page.url:
                    print("[AUTH] MFA aprovada! Redirecionamento confirmado.")
                    break
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0:
                    print(f"[AUTH] Aguardando... ({elapsed}s)")
                page.wait_for_timeout(1000)

        if time.time() - start_time >= max_wait:
            print("[AUTH] Timeout na aprovação MFA")
            return False

        print("[AUTH] Login concluído com sucesso!")
        return True

    except Exception as e:
        print(f"[AUTH] Erro durante login: {e}")
        return False
    finally:
        page.close()


def save_auth_state(browser_context):
    """
    Salva o estado da sessão em auth_login.json

    Args:
        browser_context: contexto do Playwright
    """
    auth_path = get_auth_path()
    try:
        browser_context.storage_state(path=auth_path)
        print(f"[AUTH] Storage state salvo em: {auth_path}")
    except Exception as e:
        print(f"[AUTH] Erro ao salvar storage state: {e}")


def load_or_authenticate(playwright_browser):
    """
    Carrega sessão existente ou executa novo login.

    Args:
        playwright_browser: browser do Playwright

    Returns:
        browser_context: contexto autenticado
    """
    auth_path = get_auth_path()

    if auth_login_exists():
        print(f"[AUTH] Storage state encontrado em {auth_path}")
        print("[AUTH] Carregando sessão existente...")
        try:
            context = playwright_browser.new_context(storage_state=auth_path)
            print("[AUTH] Sessão carregada com sucesso")
            return context
        except Exception as e:
            print(f"[AUTH] Erro ao carregar sessão: {e}")
            print("[AUTH] Executando novo login...")
            os.remove(auth_path)
    else:
        print("[AUTH] Storage state não encontrado")
        print("[AUTH] Executando novo login...")

    context = playwright_browser.new_context()
    if login_with_mfa(context):
        save_auth_state(context)
        return context
    else:
        print("[AUTH] Falha na autenticação")
        return None


if __name__ == '__main__':
    print("[TEST] Testando módulo de autenticação...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = load_or_authenticate(browser)
        if context:
            print("[TEST] Contexto criado com sucesso")
            context.close()
        browser.close()
