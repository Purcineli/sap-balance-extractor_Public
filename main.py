"""
Main: Orquestração do fluxo completo de automação do SAP Fiori
"""
import sys
import os
import time
from playwright.sync_api import sync_playwright
from auth import load_or_authenticate, auth_login_exists
from relatorio import navegar_para_relatorio, preencher_parametros, executar_relatorio
from download import imprimir_e_salvar_pdf, verificar_pdf_salvo
from utils import get_auth_path


def main():
    """
    Executa o fluxo completo de extração do balancete.
    """
    print("=" * 60)
    print("SAP Fiori - Automação de Extração de Balancete")
    print("=" * 60)

    t_total = time.time()

    with sync_playwright() as playwright:
        browser = None
        context = None
        page = None

        try:
            # Step 1: Inicializar browser
            print("\n[MAIN] Inicializando browser...")
            t0 = time.time()
            browser = playwright.chromium.launch(headless=False)
            print(f"[MAIN] Browser iniciado ⏱️  {time.time() - t0:.1f}s")

            # Step 2: Autenticar (login ou carregar sessão)
            print("\n[MAIN] Autenticação...")
            t0 = time.time()
            # Criar contexto com configurações apropriadas para SAP Fiori
            try:
                auth_path = get_auth_path()
                if os.path.exists(auth_path):
                    print(f"[MAIN] Carregando storage state de {auth_path}")
                    context = browser.new_context(
                        storage_state=auth_path,
                        locale='pt-BR',
                        timezone_id='America/Sao_Paulo',
                        viewport={'width': 1920, 'height': 1080}
                    )
                else:
                    print("[MAIN] Criando novo contexto para login")
                    context = browser.new_context(
                        locale='pt-BR',
                        timezone_id='America/Sao_Paulo',
                        viewport={'width': 1920, 'height': 1080}
                    )
            except Exception as e:
                print(f"[MAIN] Erro ao criar contexto: {e}")
                return False

            # Tentar autenticação
            if not os.path.exists(get_auth_path()):
                # Novo login
                from auth import login_with_mfa, save_auth_state
                page = context.new_page()
                if login_with_mfa(context):
                    save_auth_state(context)
                    page.close()
                else:
                    print("[MAIN] Erro: Falha na autenticação")
                    page.close()
                    return False
            else:
                print(f"[MAIN] Sessão carregada ⏱️  {time.time() - t0:.1f}s")

            # Step 3: Criar página e navegar para o relatório
            print("\n[MAIN] Navegação...")
            t0 = time.time()
            page = context.new_page()
            navegar_para_relatorio(page)
            print(f"[MAIN] Navegação concluída ⏱️  {time.time() - t0:.1f}s")

            # Step 4: Preencher parâmetros
            print("\n[MAIN] Preenchimento de parâmetros...")
            t0 = time.time()
            parametros = preencher_parametros(page)
            print(f"[MAIN] Parâmetros preenchidos ⏱️  {time.time() - t0:.1f}s")
            print(f"[MAIN] Parâmetros utilizados: {parametros}")

            # Step 5: Executar relatório
            print("\n[MAIN] Execução do relatório...")
            t0 = time.time()
            if not executar_relatorio(page):
                print("[MAIN] Aviso: Relatório pode não ter sido gerado corretamente")
            print(f"[MAIN] Relatório executado ⏱️  {time.time() - t0:.1f}s")

            # Step 6: Capturar PDF
            print("\n[MAIN] Captura de PDF...")
            t0 = time.time()
            if imprimir_e_salvar_pdf(page, context):
                print(f"[MAIN] PDF capturado ⏱️  {time.time() - t0:.1f}s")
            else:
                print("[MAIN] Aviso: Erro ao capturar PDF")

            # Step 7: Verificar resultado
            print("\n[MAIN] Verificação final...")
            if verificar_pdf_salvo():
                print(f"\n[MAIN] ✓ Sucesso! Balancete salvo em ~/Desktop/Balanco.pdf")
                print(f"[MAIN] ⏱️  Tempo total: {time.time() - t_total:.1f}s")
                return True
            else:
                print("\n[MAIN] ✗ Erro: PDF não foi salvo corretamente")
                return False

        except Exception as e:
            print(f"\n[MAIN] Erro crítico: {e}")
            import traceback
            traceback.print_exc()

            # Tirar screenshot de erro
            if page:
                try:
                    screenshot_path = os.path.join(os.path.dirname(__file__), 'error.png')
                    page.screenshot(path=screenshot_path)
                    print(f"[MAIN] Screenshot salvo em: {screenshot_path}")
                except:
                    pass

            return False

        finally:
            # Cleanup
            if page:
                try:
                    page.close()
                except:
                    pass
            if context:
                try:
                    context.close()
                except:
                    pass
            if browser:
                try:
                    browser.close()
                except:
                    pass

            print("\n[MAIN] Browser fechado")


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
