"""
Módulo de relatório: navegação, preenchimento de parâmetros e execução
"""
from playwright.sync_api import expect
import time
import os
import configparser
from pathlib import Path
from utils import calcular_datas


def _load_config():
    """Reads SAP configuration from config.ini"""
    config = configparser.ConfigParser()
    config_path = Path(__file__).parent / "config.ini"
    if not config_path.exists():
        raise FileNotFoundError(
            "config.ini not found. Copy config.ini.template to config.ini and fill in your values."
        )
    config.read(config_path)
    base_url = config.get("sap", "base_url").rstrip("/")
    report_id = config.get("sap", "report_id")
    return {
        "relatorio_url": f"{base_url}/sap/bc/ui2/flp/FioriLaunchpad.html#{report_id}-display",
        "estrutura_balanco": config.get("sap", "estrutura_balanco"),
        "plano_contas": config.get("sap", "plano_contas"),
    }


def aguardar_ui5_pronto(page, timeout=60000):
    """
    Aguarda o SAP UI5 framework terminar de renderizar.
    Verifica tanto a API interna do UI5 quanto a ausência de busy indicators.
    """
    print("[RELATORIO] Aguardando SAP UI5 renderizar...")

    page.wait_for_function(
        """() => {
            if (typeof sap === 'undefined' || !sap.ui || !sap.ui.getCore) return false;
            const core = sap.ui.getCore();
            return core.isInitialized() && !core.getUIDirty();
        }""",
        timeout=timeout
    )

    page.wait_for_selector(
        ".sapUiGlobalBusy, .sapUiBusy, [role='progressbar']",
        state="hidden",
        timeout=timeout
    )
    print("[RELATORIO] SAP UI5 pronto para interação")


def navegar_para_relatorio(page):
    """
    Navega para o relatório configurado em config.ini.

    Args:
        page: página do Playwright

    Raises:
        Exception: se não conseguir carregar o formulário
    """
    cfg = _load_config()
    relatorio_url = cfg["relatorio_url"]
    report_id = relatorio_url.split("#")[1].split("-")[0] if "#" in relatorio_url else "SAP_REPORT"

    print(f"[RELATORIO] Navegando para {relatorio_url}")
    page.goto(relatorio_url, wait_until='domcontentloaded')

    print("[RELATORIO] Aguardando carregamento do formulário...")
    try:
        aguardar_ui5_pronto(page, timeout=60000)
        print("[RELATORIO] SAP UI5 pronto")

        iframe_selector = f"iframe#application-{report_id}-display-iframe"
        print("[RELATORIO] Aguardando iframe do SAP ser injetado...")
        page.wait_for_selector(iframe_selector, timeout=30000)
        print("[RELATORIO] ✓ iframe encontrado!")

        print("[RELATORIO] Aguardando conteúdo do iframe carregar...")
        iframe_element = page.query_selector(iframe_selector)
        iframe_name = iframe_element.get_attribute("name")
        frame = page.frame(name=iframe_name)

        if frame:
            print("[RELATORIO] Aguardando carregamento do conteúdo do iframe...")
            frame.wait_for_load_state('domcontentloaded', timeout=30000)

            print("[RELATORIO] Aguardando campos aparecerem no iframe...")
            try:
                frame.wait_for_selector("input[type='text'], input:not([type='hidden']), select", timeout=30000)
                print("[RELATORIO] ✓ Campos encontrados no iframe!")
            except:
                print("[RELATORIO] ⚠️  Nenhum input padrão encontrado, assumindo custom elements SAP...")
                frame.wait_for_timeout(2000)

        print("[RELATORIO] Formulário carregado com sucesso")

    except Exception as e:
        print(f"[RELATORIO] Erro ao carregar formulário: {e}")
        import traceback
        traceback.print_exc()
        raise


def preencher_parametros(page):
    """
    Preenche os parâmetros do relatório.

    Os campos estão dentro de um iframe SAP, precisa acessar via frame().

    Args:
        page: página do Playwright

    Returns:
        dict: parâmetros utilizados
    """
    cfg = _load_config()
    estrutura_balanco = cfg["estrutura_balanco"]
    plano_contas = cfg["plano_contas"]

    datas = calcular_datas()
    mes_atual = datas['mes_atual']
    mes_anterior = datas['mes_anterior']
    exercicio = datas['exercicio']

    print("\n[RELATORIO] Preenchendo parâmetros...")
    print(f"  - Mês atual: {mes_atual}")
    print(f"  - Mês anterior: {mes_anterior}")
    print(f"  - Exercício: {exercicio}")
    print(f"  - Estrutura: {estrutura_balanco}")
    print(f"  - Plano de contas: {plano_contas}")

    try:
        print("\n[DEBUG] Acessando iframe do SAP...")
        relatorio_url = cfg["relatorio_url"]
        report_id = relatorio_url.split("#")[1].split("-")[0] if "#" in relatorio_url else "SAP_REPORT"
        iframe_selector = f"#application-{report_id}-display-iframe"

        iframe_element = page.query_selector(iframe_selector)

        if not iframe_element:
            print("[DEBUG] ⚠️  iframe não encontrado, tentando por name...")
            iframe_element = page.query_selector(f"iframe[name='application-{report_id}-display-iframe']")

        if not iframe_element:
            print("[DEBUG] ❌ Nenhum iframe encontrado!")
            raise RuntimeError("[RELATORIO] iframe SAP não encontrado — não é possível preencher parâmetros")

        iframe_name = iframe_element.get_attribute("name")
        print(f"[DEBUG] Entrando no iframe: {iframe_name}")
        frame = page.frame(name=iframe_name)

        if not frame:
            print("[DEBUG] ⚠️  Não conseguiu acessar o frame, tentando por locator...")
            frame = page.locator(f"iframe#{iframe_name}").frame()

        if not frame:
            print("[DEBUG] ❌ Não conseguiu acessar o frame do SAP!")
            raise RuntimeError("[RELATORIO] Não foi possível acessar o frame SAP — verifique o carregamento da página")

        print(f"[DEBUG] ✓ Frame acessado com sucesso!")

        print("\n[DEBUG] Procurando campos dentro do iframe...")
        try:
            all_inputs_in_frame = frame.query_selector_all("input[type='text'], input:not([type='hidden']), select")
            print(f"[DEBUG] Total de campos encontrados: {len(all_inputs_in_frame)}")
        except Exception as e:
            print(f"[DEBUG] Aviso ao listar campos: {e}")

        print(f"\n[RELATORIO] Preenchendo campos com IDs exatos do SAP...")

        campos_sap = [
            {
                'id': 'M0:46:2:3B306::0:34',
                'nome': 'Estrutura de Balanço/DRE',
                'valor': estrutura_balanco
            },
            {
                'id': 'M0:46:::1:34',
                'nome': 'Plano de Contas',
                'valor': plano_contas
            },
            {
                'id': 'M0:46:2:3B306::2:59',
                'nome': 'Mês Atual',
                'valor': mes_atual
            },
            {
                'id': 'M0:46:2:3B306::4:59',
                'nome': 'Mês Anterior',
                'valor': mes_anterior
            },
            {
                'id': 'M0:46:2:3B306::3:34',
                'nome': 'Exercício',
                'valor': exercicio
            }
        ]

        preenchidos = 0
        for campo_sap in campos_sap:
            campo_id = campo_sap['id']
            campo_nome = campo_sap['nome']
            campo_valor = campo_sap['valor']

            try:
                campo = frame.wait_for_selector(f'[id="{campo_id}"]', state="visible", timeout=10000)

                if campo:
                    print(f"[RELATORIO] {campo_nome}: Encontrado (ID={campo_id})")

                    campo.click()
                    campo.press('Control+A')
                    campo.fill(campo_valor)
                    campo.press('Tab')

                    frame.wait_for_function(
                        "() => !document.querySelector('.sapUiGlobalBusy, .sapUiBusy, [role=\"progressbar\"]')",
                        timeout=10000
                    )

                    print(f"[RELATORIO] ✓ {campo_nome} preenchido: {campo_valor}")
                    preenchidos += 1
                else:
                    print(f"[RELATORIO] ⚠️  {campo_nome} não encontrado (ID={campo_id})")
            except Exception as e:
                print(f"[RELATORIO] ❌ Erro ao preencher {campo_nome}: {e}")

        print(f"\n[RELATORIO] Total de campos preenchidos: {preenchidos}/5")

        return {
            'mes_atual': mes_atual,
            'mes_anterior': mes_anterior,
            'exercicio': exercicio,
            'estrutura': estrutura_balanco,
            'plano_contas': plano_contas
        }

    except Exception as e:
        print(f"[RELATORIO] Erro ao preencher parâmetros: {e}")
        import traceback
        traceback.print_exc()
        raise


def encontrar_botao_com_timeout(page, seletores, timeout=15000):
    """
    Tenta cada seletor com espera real, retorna o primeiro encontrado.
    Usa o resultado do wait_for_selector diretamente para evitar TOCTOU.
    """
    selector_combinado = ", ".join(seletores)
    try:
        return page.wait_for_selector(selector_combinado, state="visible", timeout=timeout)
    except Exception:
        return None


def aguardar_processamento_sap(page, timeout_total=120000):
    """
    Aguarda o SAP processar: detecta início do loading, depois aguarda fim.
    Usa um padrão robusto de two-phase para evitar falsos positivos.
    """
    import time
    t_start = time.monotonic()
    deadline = t_start + timeout_total / 1000
    BUSY_SELECTOR = ".sapUiGlobalBusy, .sapUiBusy, [role='progressbar']"

    try:
        page.wait_for_selector(BUSY_SELECTOR, state="visible", timeout=3000)
        print("[RELATORIO] Loading iniciado, aguardando conclusão...")
        busy_started = True
    except Exception:
        busy_started = False
        print("[RELATORIO] Nenhum busy indicator detectado (resposta rápida)")

    if not busy_started:
        page.wait_for_timeout(1000)
        try:
            page.wait_for_selector(BUSY_SELECTOR, state="visible", timeout=1000)
            busy_started = True
            print("[RELATORIO] Loading detectado (deferred), aguardando conclusão...")
        except Exception:
            print("[RELATORIO] Processamento concluído sem indicadores visuais")

    if busy_started:
        remaining_ms = int((deadline - time.monotonic()) * 1000)
        try:
            page.wait_for_selector(
                BUSY_SELECTOR,
                state="hidden",
                timeout=max(remaining_ms, 30000)
            )
            elapsed = time.monotonic() - t_start
            print(f"[RELATORIO] Processamento concluído ⏱️  {elapsed:.1f}s")
            return True
        except Exception as e:
            print(f"[RELATORIO] Timeout aguardando conclusão: {e}")
            page.wait_for_timeout(5000)
            return True

    return True


def executar_relatorio(page):
    """
    Executa o relatório pressionando o botão Executar (F8).
    O botão está dentro do iframe do SAP.

    Args:
        page: página do Playwright

    Raises:
        Exception: se não conseguir executar o relatório
    """
    print("\n[RELATORIO] Executando relatório...")

    try:
        cfg = _load_config()
        relatorio_url = cfg["relatorio_url"]
        report_id = relatorio_url.split("#")[1].split("-")[0] if "#" in relatorio_url else "SAP_REPORT"
        iframe_selector = f"#application-{report_id}-display-iframe"

        iframe_element = page.query_selector(iframe_selector)
        if not iframe_element:
            iframe_element = page.query_selector(f"iframe[name='application-{report_id}-display-iframe']")

        if not iframe_element:
            print("[RELATORIO] ⚠️  iframe não encontrado, tentando F8...")
            page.keyboard.press('F8')
            page.wait_for_timeout(2000)
            return True

        iframe_name = iframe_element.get_attribute("name")
        frame = page.frame(name=iframe_name)

        if not frame:
            print("[RELATORIO] ⚠️  Não conseguiu acessar o frame, tentando F8...")
            page.keyboard.press('F8')
            page.wait_for_timeout(2000)
            return True

        print(f"[DEBUG] Procurando botão Executar...")

        executar_id = "M0:50::btn[8]"

        try:
            executar_button = frame.wait_for_selector(
                f'[id="{executar_id}"]',
                state="visible",
                timeout=10000
            )
            print(f"[RELATORIO] Botão Executar encontrado (ID={executar_id})")
            executar_button.click()
            print("[RELATORIO] ✓ Botão Executar clicado")
        except Exception as e:
            print(f"[RELATORIO] Botão Executar não encontrado: {e}, tentando F8...")
            frame.focus("body")
            page.keyboard.press('F8')

        success = aguardar_processamento_sap(page, timeout_total=120000)
        if not success:
            raise TimeoutError("[RELATORIO] Timeout aguardando processamento do relatório após execução")
        return True

    except Exception as e:
        print(f"[RELATORIO] Erro ao executar relatório: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("[TEST] Testando módulo de relatório...")
    datas = calcular_datas()
    print(f"Datas calculadas: {datas}")
