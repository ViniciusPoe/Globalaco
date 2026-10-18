# -*- coding: utf-8 -*-
"""Principais cidades por UF, ordenadas por populacao (estimativa IBGE 2023).

Usadas para subdividir buscas na Places API por cidade, garantindo
resultados unicos a cada consulta em vez de repetir os mesmos ~60 da capital.
"""

from __future__ import annotations

# Top ~15 cidades por estado (populacao > ~80 mil em estados grandes,
# ajustado para estados menores).  Ordem: maior populacao primeiro.
CIDADES_POR_UF: dict[str, tuple[str, ...]] = {
    "AC": (
        "Rio Branco", "Cruzeiro do Sul", "Sena Madureira", "Tarauacá",
        "Feijó", "Brasiléia", "Senador Guiomard",
    ),
    "AL": (
        "Maceió", "Arapiraca", "Rio Largo", "Palmeira dos Índios",
        "União dos Palmares", "Penedo", "São Miguel dos Campos",
        "Coruripe", "Delmiro Gouveia", "Marechal Deodoro",
    ),
    "AP": (
        "Macapá", "Santana", "Laranjal do Jari", "Oiapoque",
        "Mazagão", "Porto Grande", "Tartarugalzinho",
    ),
    "AM": (
        "Manaus", "Parintins", "Itacoatiara", "Manacapuru",
        "Coari", "Tefé", "Tabatinga", "Maués", "Iranduba",
        "Humaitá",
    ),
    "BA": (
        "Salvador", "Feira de Santana", "Vitória da Conquista",
        "Camaçari", "Itabuna", "Juazeiro", "Lauro de Freitas",
        "Ilhéus", "Jequié", "Teixeira de Freitas", "Alagoinhas",
        "Barreiras", "Porto Seguro", "Simões Filho", "Paulo Afonso",
    ),
    "CE": (
        "Fortaleza", "Caucaia", "Juazeiro do Norte", "Maracanaú",
        "Sobral", "Crato", "Itapipoca", "Maranguape", "Iguatu",
        "Quixadá", "Pacatuba", "Aquiraz", "Canindé", "Russas",
    ),
    "DF": (
        "Brasília", "Taguatinga", "Ceilândia", "Samambaia",
        "Plano Piloto", "Águas Claras", "Gama", "Santa Maria",
    ),
    "ES": (
        "Vila Velha", "Serra", "Cariacica", "Vitória", "Cachoeiro de Itapemirim",
        "Linhares", "São Mateus", "Colatina", "Guarapari", "Aracruz",
    ),
    "GO": (
        "Goiânia", "Aparecida de Goiânia", "Anápolis", "Rio Verde",
        "Luziânia", "Águas Lindas de Goiás", "Valparaíso de Goiás",
        "Trindade", "Formosa", "Novo Gama", "Itumbiara", "Senador Canedo",
        "Catalão", "Jataí", "Planaltina",
    ),
    "MA": (
        "São Luís", "Imperatriz", "São José de Ribamar", "Timon",
        "Caxias", "Codó", "Paço do Lumiar", "Açailândia", "Bacabal",
        "Santa Inês", "Balsas", "Chapadinha",
    ),
    "MT": (
        "Cuiabá", "Várzea Grande", "Rondonópolis", "Sinop",
        "Tangará da Serra", "Cáceres", "Sorriso", "Lucas do Rio Verde",
        "Primavera do Leste", "Barra do Garças", "Alta Floresta",
    ),
    "MS": (
        "Campo Grande", "Dourados", "Três Lagoas", "Corumbá",
        "Ponta Porã", "Naviraí", "Nova Andradina", "Aquidauana",
        "Sidrolândia", "Paranaíba", "Maracaju",
    ),
    "MG": (
        "Belo Horizonte", "Uberlândia", "Contagem", "Juiz de Fora",
        "Betim", "Montes Claros", "Ribeirão das Neves", "Uberaba",
        "Governador Valadares", "Ipatinga", "Sete Lagoas", "Divinópolis",
        "Santa Luzia", "Poços de Caldas", "Patos de Minas",
    ),
    "PA": (
        "Belém", "Ananindeua", "Santarém", "Marabá", "Parauapebas",
        "Castanhal", "Abaetetuba", "Cametá", "Marituba", "Bragança",
        "Tucuruí", "Altamira", "Barcarena",
    ),
    "PB": (
        "João Pessoa", "Campina Grande", "Santa Rita", "Patos",
        "Bayeux", "Sousa", "Cabedelo", "Cajazeiras", "Guarabira",
        "Sapé",
    ),
    "PR": (
        "Curitiba", "Londrina", "Maringá", "Ponta Grossa", "Cascavel",
        "São José dos Pinhais", "Foz do Iguaçu", "Colombo",
        "Guarapuava", "Paranaguá", "Araucária", "Toledo",
        "Apucarana", "Campo Largo", "Umuarama",
    ),
    "PE": (
        "Recife", "Jaboatão dos Guararapes", "Olinda", "Caruaru",
        "Petrolina", "Paulista", "Cabo de Santo Agostinho", "Camaragibe",
        "Garanhuns", "Vitória de Santo Antão", "Igarassu",
        "São Lourenço da Mata", "Abreu e Lima",
    ),
    "PI": (
        "Teresina", "Parnaíba", "Picos", "Piripiri", "Floriano",
        "Campo Maior", "Barras", "União", "Altos", "José de Freitas",
    ),
    "RJ": (
        "Rio de Janeiro", "São Gonçalo", "Duque de Caxias", "Nova Iguaçu",
        "Niterói", "Belford Roxo", "São João de Meriti", "Campos dos Goytacazes",
        "Petrópolis", "Volta Redonda", "Magé", "Macaé", "Itaboraí",
        "Mesquita", "Nova Friburgo",
    ),
    "RN": (
        "Natal", "Mossoró", "Parnamirim", "São Gonçalo do Amarante",
        "Macaíba", "Ceará-Mirim", "Caicó", "Açu", "Currais Novos",
        "São José de Mipibu",
    ),
    "RS": (
        "Porto Alegre", "Caxias do Sul", "Pelotas", "Canoas",
        "Santa Maria", "Gravataí", "Viamão", "Novo Hamburgo",
        "São Leopoldo", "Rio Grande", "Alvorada", "Passo Fundo",
        "Sapucaia do Sul", "Cachoeirinha", "Santa Cruz do Sul",
    ),
    "RO": (
        "Porto Velho", "Ji-Paraná", "Ariquemes", "Vilhena",
        "Cacoal", "Rolim de Moura", "Jaru", "Guajará-Mirim",
    ),
    "RR": (
        "Boa Vista", "Rorainópolis", "Caracaraí", "Alto Alegre",
        "Pacaraima", "Cantá",
    ),
    "SC": (
        "Joinville", "Florianópolis", "Blumenau", "São José",
        "Chapecó", "Itajaí", "Criciúma", "Jaraguá do Sul",
        "Palhoça", "Lages", "Balneário Camboriú", "Brusque",
        "Tubarão", "São Bento do Sul", "Caçador",
    ),
    "SP": (
        "São Paulo", "Guarulhos", "Campinas", "São Bernardo do Campo",
        "Santo André", "São José dos Campos", "Osasco", "Ribeirão Preto",
        "Sorocaba", "Santos", "São José do Rio Preto", "Mogi das Cruzes",
        "Diadema", "Jundiaí", "Piracicaba", "Carapicuíba", "Bauru",
        "Itaquaquecetuba", "São Vicente", "Franca", "Praia Grande",
        "Guarujá", "Taubaté", "Limeira", "Suzano", "Taboão da Serra",
        "Sumaré", "Barueri", "Embu das Artes", "Indaiatuba",
    ),
    "SE": (
        "Aracaju", "Nossa Senhora do Socorro", "Lagarto",
        "Itabaiana", "São Cristóvão", "Estância", "Tobias Barreto",
        "Simão Dias",
    ),
    "TO": (
        "Palmas", "Araguaína", "Gurupi", "Porto Nacional",
        "Paraíso do Tocantins", "Colinas do Tocantins", "Guaraí",
    ),
}

# Top ~30 cidades do Brasil por populacao — usadas para busca de fornecedores
# sem filtro de UF (cobre todas as regioes do pais).
CIDADES_PRINCIPAIS_BRASIL: tuple[str, ...] = (
    "São Paulo SP",
    "Rio de Janeiro RJ",
    "Brasília DF",
    "Salvador BA",
    "Fortaleza CE",
    "Belo Horizonte MG",
    "Manaus AM",
    "Curitiba PR",
    "Recife PE",
    "Goiânia GO",
    "Porto Alegre RS",
    "Belém PA",
    "Guarulhos SP",
    "Campinas SP",
    "São Luís MA",
    "Maceió AL",
    "Campo Grande MS",
    "Joinville SC",
    "Uberlândia MG",
    "Ribeirão Preto SP",
    "São José dos Campos SP",
    "Sorocaba SP",
    "Londrina PR",
    "Maringá PR",
    "Vitória ES",
    "Natal RN",
    "João Pessoa PB",
    "Teresina PI",
    "Cuiabá MT",
    "Florianópolis SC",
)
