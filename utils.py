"""
Utilidades: cálculo de datas e helpers
"""
from datetime import date
from dateutil.relativedelta import relativedelta
from pathlib import Path
import os


def calcular_datas():
    """
    Calcula mês atual, mês anterior e exercício (ano).
    Regra: Se mês anterior é dezembro, exercício é o ano anterior.

    Returns:
        dict: {
            'mes_atual': 'MM' (ex: '03'),
            'mes_anterior': 'MM' (ex: '02'),
            'exercicio': 'YYYY' (ex: '2026' ou '2025')
        }
    """
    hoje = date.today()
    mes_atual = f"{hoje.month:02d}"

    mes_anterior_dt = hoje - relativedelta(months=1)
    mes_anterior = f"{mes_anterior_dt.month:02d}"

    # Regra: se mês anterior é dezembro, o exercício é o ano anterior
    if mes_anterior_dt.month == 12:
        exercicio = str(mes_anterior_dt.year)
    else:
        exercicio = str(hoje.year)

    return {
        'mes_atual': mes_atual,
        'mes_anterior': mes_anterior,
        'exercicio': exercicio
    }


def get_desktop_path():
    """
    Retorna o caminho do Desktop do usuário.
    """
    return str(Path.home() / 'Desktop')


def get_balanco_path():
    """
    Retorna o caminho completo para ~/Desktop/Balanco.pdf
    """
    return os.path.join(get_desktop_path(), 'Balanco.pdf')


def get_auth_path():
    """
    Retorna o caminho para auth_login.json (raiz do script)
    """
    return os.path.join(os.path.dirname(__file__), 'auth_login.json')


if __name__ == '__main__':
    datas = calcular_datas()
    print(f"Mês atual: {datas['mes_atual']}")
    print(f"Mês anterior: {datas['mes_anterior']}")
    print(f"Exercício: {datas['exercicio']}")
    print(f"Desktop: {get_desktop_path()}")
    print(f"Balanco.pdf: {get_balanco_path()}")
    print(f"auth_login.json: {get_auth_path()}")
