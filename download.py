"""
Módulo de download: captura e salvamento do PDF
"""
import os
import time
from pathlib import Path
from utils import get_balanco_path


def encontrar_botao_com_timeout(page, seletores, timeout=15000):
    """
    Tenta cada seletor com espera real, retorna o primeiro encontrado.
    Usa o resultado do wait_for_selector diretamente para evitar TOCTOU.
    """
    selector_combinado = ", ".join(seletores)
    try:
        # wait_for_selector retorna o elemento diretamente
        return page.wait_for_selector(selector_combinado, state="visible", timeout=timeout)
    except Exception:
        return None


def imprimir_e_salvar_pdf(page, browser_context):
    """
    Clica em Imprimir, confirma, aguarda PDF em nova aba e salva no Desktop.
    Usa expect_page para capturar corretamente a nova aba.

    Args:
        page: página principal do Playwright
        browser_context: contexto do browser

    Returns:
        bool: True se PDF foi salvo com sucesso
    """
    print("\n[DOWNLOAD] Iniciando captura de PDF...")
    t_download_start = time.time()

    try:
        # Acessar iframe para encontrar os botões
        print("[DEBUG] Acessando iframe para encontrar botões...")
        try:
            iframe_element = page.query_selector("#application-S_ALR_87012284-display-iframe")
            if not iframe_element:
                iframe_element = page.query_selector("iframe[name='application-S_ALR_87012284-display-iframe']")

            frame = None
            if iframe_element:
                iframe_name = iframe_element.get_attribute("name")
                frame = page.frame(name=iframe_name)
        except Exception as e:
            print(f"[DEBUG] Aviso ao acessar iframe: {e}")
            frame = None

        # ID exato do botão Imprimir conforme PRD
        imprimir_id = "M0:49::btn[86]"

        # Step 1-2: Usar expect_page para aguardar a nova aba
        # IMPORTANTE: A ação que abre a aba deve estar DENTRO do bloco with
        print("\n[DOWNLOAD] Aguardando abertura de nova aba com PDF...")
        t_imprimir = time.time()

        # Clique em Imprimir DENTRO de expect_page
        # A ação que abre a nova aba deve estar dentro do contexto
        with browser_context.expect_page(timeout=45000) as nova_aba_info:
            # Adquirir o botão Imprimir fresh, just before clicking
            imprimir_button = None
            if frame:
                try:
                    imprimir_button = frame.wait_for_selector(
                        f'[id="{imprimir_id}"]',
                        state="visible",
                        timeout=10000
                    )
                    print(f"[DOWNLOAD] Botão Imprimir encontrado (ID={imprimir_id})")
                except Exception as e:
                    print(f"[DOWNLOAD] Botão Imprimir não encontrado no frame: {e}")

            if imprimir_button:
                try:
                    imprimir_button.click()
                    print("[DOWNLOAD] ✓ Botão Imprimir clicado")
                except Exception as e:
                    print(f"[DOWNLOAD] Erro ao clicar botão: {e}, tentando Ctrl+P...")
                    try:
                        page.keyboard.press('Control+P')
                    except:
                        pass
            else:
                print("[DOWNLOAD] Botão não encontrado, tentando Ctrl+P...")
                try:
                    page.keyboard.press('Control+P')
                except Exception as e:
                    print(f"[DOWNLOAD] Aviso ao pressionar Ctrl+P: {e}")

            # Step 3: Procurar e clicar no botão "Confirmar/Avançar" (está dentro do frame)
            print("[DOWNLOAD] Clicando no botão Confirmar para abrir visualização de PDF...")

            confirmar_id = "M1:48::btn[13]"

            try:
                # Procurar o botão usando seletor de atributo — no frame, não na page!
                if frame:
                    try:
                        confirmar_button = frame.wait_for_selector(
                            f'[id="{confirmar_id}"], div[role="button"][title*="Avançar"]',
                            state="visible",
                            timeout=15000
                        )
                        if confirmar_button:
                            print(f"[DOWNLOAD] ✓ Botão Confirmar encontrado")
                            confirmar_button.click()
                            print("[DOWNLOAD] ✓ Botão Confirmar clicado")
                        else:
                            # Confirmar não encontrado — tentar Shift+F1 como fallback
                            print("[DOWNLOAD] Botão Confirmar não encontrado, tentando Shift+F1...")
                            page.keyboard.press('Shift+F1')
                    except Exception as e:
                        print(f"[DOWNLOAD] Erro ao procurar Confirmar: {e}, tentando Shift+F1...")
                        try:
                            page.keyboard.press('Shift+F1')
                        except:
                            pass
            except Exception as e:
                print(f"[DOWNLOAD] Erro na ação de confirmação: {e}")

        # Obter a nova aba aberta
        print(f"[DOWNLOAD] Obtendo referência da nova aba... ⏱️  {time.time() - t_imprimir:.1f}s")
        try:
            pdf_page = nova_aba_info.value
            print("[DOWNLOAD] ✅ NOVA ABA CAPTURADA!")
            print(f"[DOWNLOAD] URL da nova aba: {pdf_page.url}")
        except Exception as e:
            print(f"[DOWNLOAD] ❌ ERRO ao obter nova aba: {e}")
            return False

        try:
            print("[DOWNLOAD] Aguardando carregamento completo da página...")
            t_load = time.time()
            pdf_page.wait_for_load_state('domcontentloaded', timeout=30000)
            print(f"[DOWNLOAD] DOM carregado ⏱️  {time.time() - t_load:.1f}s")

            pdf_page.wait_for_load_state('load', timeout=60000)
            print(f"[DOWNLOAD] Página completamente carregada ⏱️  {time.time() - t_load:.1f}s")

            # Aguardar ao menos um iframe estar presente no DOM
            t_iframe = time.time()
            try:
                pdf_page.wait_for_selector("iframe", state="attached", timeout=5000)
                print(f"[DOWNLOAD] iframe detectado ⏱️  {time.time() - t_iframe:.1f}s")
            except Exception:
                print("[DOWNLOAD] Sem iframes detectados, prosseguindo...")

            print("[DOWNLOAD] PROCURANDO BOTÃO DE DOWNLOAD NA PÁGINA...")

            # Procurar pelo botão de download específico: <cr-icon-button id="save" aria-label="Baixar">
            print("[DOWNLOAD] Buscando: <cr-icon-button id='save' aria-label='Baixar'>")

            try:
                # Tentar encontrar o botão via CSS (quick check — botão está em Shadow DOM/frame)
                download_selectors = [
                    "cr-icon-button#save",
                    "[id='save']",
                    "button[title='Baixar']",
                    "[aria-label='Baixar']",
                ]

                download_button = None
                for selector in download_selectors:
                    try:
                        download_button = pdf_page.wait_for_selector(
                            selector,
                            state="visible",
                            timeout=500  # quick check — geralmente está em frame/Shadow DOM
                        )
                        print(f"[DOWNLOAD] ✅ BOTÃO ENCONTRADO VIA CSS: {selector}")
                        break
                    except:
                        pass

                if download_button:
                    print("[DOWNLOAD] ✅ BOTÃO ENCONTRADO - CLICANDO...")
                    with pdf_page.expect_download(timeout=60000) as dl_info:
                        download_button.click()
                        print("[DOWNLOAD] Aguardando download...")

                    download = dl_info.value
                    pdf_path = get_balanco_path()
                    download.save_as(pdf_path)
                    print(f"[DOWNLOAD] ✅ PDF SALVO: {os.path.getsize(pdf_path)} bytes")
                    pdf_page.close()
                    return True
                else:
                    print("[DOWNLOAD] Botão não encontrado - está em Shadow DOM")
                    print("[DOWNLOAD] Tentando via Locator (penetra Shadow DOM)...")

                    try:
                        print("[DOWNLOAD] Procurando botão em iframes...")

                        # O botão pode estar em um iframe dentro da página
                        frames = pdf_page.frames
                        print(f"[DOWNLOAD] Total de frames: {len(frames)}")

                        for i, frame in enumerate(frames):
                            try:
                                # Procurar o botão em cada frame
                                save_btn = frame.query_selector("cr-icon-button#save, [id='save'], button[aria-label='Baixar']")
                                if save_btn:
                                    print(f"[DOWNLOAD] ✅ Botão encontrado no frame {i}!")
                                    t_click = time.time()

                                    with pdf_page.expect_download(timeout=60000) as dl_info:
                                        save_btn.click()
                                        print(f"[DOWNLOAD] ✅ Botão clicado! Aguardando download...")

                                    t_save = time.time()
                                    print(f"[DOWNLOAD] Download interceptado ⏱️  {t_save - t_click:.1f}s")
                                    download = dl_info.value
                                    pdf_path = get_balanco_path()
                                    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
                                    download.save_as(pdf_path)

                                    file_size = os.path.getsize(pdf_path)
                                    print(f"[DOWNLOAD] ✅✅✅ PDF COMPLETO SALVO! ⏱️  {time.time() - t_save:.1f}s para salvar")
                                    print(f"[DOWNLOAD] Arquivo: {pdf_path}")
                                    print(f"[DOWNLOAD] Tamanho: {file_size} bytes ({file_size/1024/1024:.1f} MB)")
                                    pdf_page.close()
                                    return True
                            except Exception as frame_error:
                                pass

                        print("[DOWNLOAD] Botão não encontrado em nenhum frame")
                        print("[DOWNLOAD] Tentando JavaScript (força bruta)...")

                        # Última tentativa: JavaScript que tenta encontrar e clicar em qualquer botão com 'save' ou 'download'
                        with pdf_page.expect_download(timeout=60000) as dl_info:
                            pdf_page.evaluate("""() => {
                                // Procurar por ID
                                let btn = document.getElementById('save');
                                if (btn) {
                                    btn.click();
                                    return 'clicou por ID';
                                }

                                // Procurar por aria-label
                                btn = document.querySelector('[aria-label="Baixar"]');
                                if (btn) {
                                    btn.click();
                                    return 'clicou por aria-label';
                                }

                                // Procurar por title
                                btn = document.querySelector('[title="Baixar"]');
                                if (btn) {
                                    btn.click();
                                    return 'clicou por title';
                                }

                                // Procurar qualquer coisa com 'baixar' no texto
                                const buttons = document.querySelectorAll('button, [role="button"], cr-icon-button');
                                for (let b of buttons) {
                                    if (b.textContent.includes('Baixar') || b.getAttribute('aria-label')?.includes('Baixar')) {
                                        b.click();
                                        return 'clicou por texto';
                                    }
                                }

                                return 'nenhum botão encontrado';
                            }""")
                            print("[DOWNLOAD] ✅ JavaScript executado!")
                            print("[DOWNLOAD] Aguardando download...")

                        download = dl_info.value
                        pdf_path = get_balanco_path()
                        os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
                        download.save_as(pdf_path)

                        file_size = os.path.getsize(pdf_path)
                        print(f"[DOWNLOAD] ✅✅✅ PDF COMPLETO SALVO!")
                        print(f"[DOWNLOAD] Arquivo: {pdf_path}")
                        print(f"[DOWNLOAD] Tamanho: {file_size} bytes")
                        pdf_page.close()
                        return True

                    except Exception as error:
                        print(f"[DOWNLOAD] ❌ Nenhum método funcionou: {error}")
                        pdf_page.close()
                        return False

            except Exception as e:
                print(f"[DOWNLOAD] Erro ao clicar download: {e}")
                import traceback
                traceback.print_exc()
                pdf_page.close()
                return False

        except Exception as e:
            print(f"[DOWNLOAD] Erro geral: {e}")
            import traceback
            traceback.print_exc()
            return False

    except Exception as e:
        print(f"[DOWNLOAD] Erro durante captura de PDF: {e}")
        import traceback
        traceback.print_exc()
        return False


def verificar_pdf_salvo():
    """
    Verifica se o arquivo PDF foi salvo corretamente.

    Returns:
        bool: True se arquivo existe e tem tamanho > 0
    """
    pdf_path = get_balanco_path()
    if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
        tamanho = os.path.getsize(pdf_path)
        print(f"[DOWNLOAD] PDF verificado: {pdf_path} ({tamanho} bytes)")
        return True
    else:
        print(f"[DOWNLOAD] Erro: PDF não foi salvo ou está vazio")
        return False


if __name__ == '__main__':
    print("[TEST] Testando módulo de download...")
    pdf_path = get_balanco_path()
    print(f"Caminho esperado para PDF: {pdf_path}")
