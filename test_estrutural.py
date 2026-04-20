"""
Teste estrutural: validar cada componente sem precisar de credenciais reais
"""
import os
import sys
from pathlib import Path


def test_utils():
    """Teste do módulo utils"""
    print("\n" + "="*60)
    print("TEST 1: Módulo utils.py")
    print("="*60)

    try:
        from utils import (
            calcular_datas,
            get_desktop_path,
            get_balanco_path,
            get_auth_path
        )

        # Teste 1.1: Cálculo de datas
        print("\n[TEST 1.1] Cálculo de datas...")
        datas = calcular_datas()
        assert 'mes_atual' in datas
        assert 'mes_anterior' in datas
        assert 'exercicio' in datas
        assert len(datas['mes_atual']) == 2
        assert len(datas['mes_anterior']) == 2
        assert len(datas['exercicio']) == 4
        print(f"  ✓ Datas calculadas: {datas}")

        # Teste 1.2: Caminhos
        print("\n[TEST 1.2] Caminhos...")
        desktop = get_desktop_path()
        balanco_path = get_balanco_path()
        auth_path = get_auth_path()

        # Desktop pode não existir, mas o caminho deve ser válido
        assert isinstance(desktop, str) and len(desktop) > 0, f"Desktop inválido: {desktop}"
        assert balanco_path.endswith('Balanco.pdf'), f"Caminho PDF incorreto: {balanco_path}"
        assert auth_path.endswith('auth_login.json'), f"Caminho auth incorreto: {auth_path}"

        print(f"  ✓ Desktop: {desktop}")
        print(f"  ✓ Balanco.pdf: {balanco_path}")
        print(f"  ✓ auth_login.json: {auth_path}")

        print("\n✓ UTILS OK")
        return True

    except Exception as e:
        print(f"\n✗ UTILS FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_imports():
    """Teste de importações dos módulos"""
    print("\n" + "="*60)
    print("TEST 2: Importações de módulos")
    print("="*60)

    try:
        print("\n[TEST 2.1] Importando relatorio.py...")
        from relatorio import (
            navegar_para_relatorio,
            preencher_parametros,
            executar_relatorio,
            encontrar_botao_com_timeout,
            aguardar_processamento_sap
        )
        print("  ✓ relatorio.py importado")

        print("\n[TEST 2.2] Importando auth.py...")
        from auth import (
            auth_login_exists,
            login_with_mfa,
            save_auth_state,
            load_or_authenticate
        )
        print("  ✓ auth.py importado")

        print("\n[TEST 2.3] Importando download.py...")
        from download import (
            imprimir_e_salvar_pdf,
            verificar_pdf_salvo,
            encontrar_botao_com_timeout as find_button
        )
        print("  ✓ download.py importado")

        print("\n✓ IMPORTS OK")
        return True

    except Exception as e:
        print(f"\n✗ IMPORTS FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_auth_state():
    """Teste do gerenciamento de auth state"""
    print("\n" + "="*60)
    print("TEST 3: Gerenciamento de auth state")
    print("="*60)

    try:
        from auth import auth_login_exists
        from utils import get_auth_path

        print("\n[TEST 3.1] Verificar existência de auth_login.json...")
        exists = auth_login_exists()
        auth_path = get_auth_path()

        if exists:
            print(f"  ✓ auth_login.json já existe em {auth_path}")
            # Verificar tamanho
            size = os.path.getsize(auth_path)
            print(f"  ✓ Tamanho: {size} bytes")
        else:
            print(f"  ℹ auth_login.json não existe (será criado no primeiro login)")

        print("\n✓ AUTH STATE OK")
        return True

    except Exception as e:
        print(f"\n✗ AUTH STATE FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_git_ignore():
    """Teste do .gitignore"""
    print("\n" + "="*60)
    print("TEST 4: Configuração .gitignore")
    print("="*60)

    try:
        print("\n[TEST 4.1] Verificar .gitignore...")
        gitignore_path = os.path.join(os.path.dirname(__file__), '.gitignore')
        assert os.path.exists(gitignore_path), ".gitignore não existe"

        with open(gitignore_path, 'r') as f:
            content = f.read()

        # Verificar se auth_login.json está no .gitignore
        assert 'auth_login.json' in content, "auth_login.json não está em .gitignore"
        print("  ✓ auth_login.json está em .gitignore")

        # Verificar se venv está no .gitignore
        assert 'venv' in content, "venv não está em .gitignore"
        print("  ✓ venv está em .gitignore")

        print("\n✓ GITIGNORE OK")
        return True

    except Exception as e:
        print(f"\n✗ GITIGNORE FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_requirements():
    """Teste das dependências"""
    print("\n" + "="*60)
    print("TEST 5: Dependências instaladas")
    print("="*60)

    try:
        print("\n[TEST 5.1] Verificar playwright...")
        import playwright
        try:
            version = playwright.__version__
        except:
            # Versão pode estar em outro lugar
            version = "desconhecida"
        print(f"  ✓ playwright {version} instalado")

        print("\n[TEST 5.2] Verificar python-dateutil...")
        import dateutil
        print(f"  ✓ python-dateutil instalado")

        print("\n[TEST 5.3] Verificar Playwright sync API...")
        from playwright.sync_api import sync_playwright
        print("  ✓ Playwright sync API disponível")

        print("\n✓ REQUIREMENTS OK")
        return True

    except Exception as e:
        print(f"\n✗ REQUIREMENTS FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_estrutura_projeto():
    """Teste da estrutura de arquivos"""
    print("\n" + "="*60)
    print("TEST 6: Estrutura de arquivos do projeto")
    print("="*60)

    try:
        base_dir = os.path.dirname(__file__)
        required_files = [
            'main.py',
            'auth.py',
            'relatorio.py',
            'download.py',
            'utils.py',
            'requirements.txt',
            '.gitignore',
            'README.md'
        ]

        print("\n[TEST 6.1] Verificar arquivos necessários...")
        for filename in required_files:
            filepath = os.path.join(base_dir, filename)
            assert os.path.exists(filepath), f"{filename} não existe"
            size = os.path.getsize(filepath)
            assert size > 0, f"{filename} está vazio"
            print(f"  ✓ {filename} ({size} bytes)")

        print("\n✓ ESTRUTURA OK")
        return True

    except Exception as e:
        print(f"\n✗ ESTRUTURA FALHOU: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Executar todos os testes"""
    print("\n" + "🧪 " * 20)
    print("TESTE ESTRUTURAL - SAP Fiori Balancete Extractor")
    print("🧪 " * 20)

    tests = [
        ("Utils", test_utils),
        ("Imports", test_imports),
        ("Auth State", test_auth_state),
        ("Gitignore", test_git_ignore),
        ("Requirements", test_requirements),
        ("Estrutura", test_estrutura_projeto),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} falhou com exceção: {e}")
            results.append((name, False))

    # Resumo
    print("\n" + "="*60)
    print("RESUMO DOS TESTES")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASSOU" if result else "✗ FALHOU"
        print(f"  {name:20} {status}")

    print(f"\nTotal: {passed}/{total} testes passaram")

    if passed == total:
        print("\n✓ TODOS OS TESTES PASSARAM!")
        print("\nPróximos passos:")
        print("  1. Execute: python main.py")
        print("  2. Faça login com suas credenciais")
        print("  3. Autorize no autenticador Microsoft")
        print("  4. O PDF será salvo em ~/Desktop/Balanco.pdf")
        return 0
    else:
        print("\n✗ ALGUNS TESTES FALHARAM")
        return 1


if __name__ == '__main__':
    sys.exit(main())
