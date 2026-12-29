# Análise RFM — Online Retail

## Índice

- [Sobre o Projeto](#sobre-o-projeto)
- [Metodologia e Tratamento dos Dados](#metodologia-e-tratamento-dos-dados)
- [Perguntas de Negócio e Insights](#perguntas-de-negócio-e-insights)
- [Demonstração do Dashboard](#demonstração-do-dashboard)
- [Estrutura do Repositório](#estrutura-do-repositório)
- [Tecnologias Utilizadas](#tecnologias-utilizadas)
- [Como Executar](#como-executar)
- [Contato](#contato)

---

## Sobre o Projeto

O projeto em questão é feito sobre o contexto de uma loja de varejo online, sem loja física, sediada no Reino Unido. Utiliza a base de dados [Online Retail Dataset](https://www.kaggle.com/datasets/ulrikthygepedersen/online-retail-dataset), retirada do [Kaggle](https://www.kaggle.com/) para fazer uma análise de RFM, análise essa que busca separar os clientes em grupos a fim de organizar estratégias de compra e a contribuição de cada grupo na receita.

Os dados presentes no conjunto são de 01/12/2010 até 09/12/2011. Composto pelas colunas: InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID e Country. As quais entregam dados referentes aos clientes, seu país, sua compra, detalhes do produto, data, além de detalhes de receita (quantidade de produto e preço unitário). Ainda, a base de dados usa seus valores monetários na moeda Libra Esterlina (£).

O projeto foi feito primordialmente com o objetivo de aplicar, desenvolver e demonstrar as minhas habilidades sobre um modelo de análise, práticas de Git/GitHub, tratamento de dados e uso do framework Streamlit.

[↑ Voltar ao topo](#índice)

---

## Metodologia e Tratamento dos Dados

O tratamento de dados teve sua primeira etapa na identificação de possíveis erros, iniciada no arquivo `initial_inspections.ipynb`, mas se concluiu no arquivo dedicado `data_cleaning.ipynb`. Ambos localizados na pasta `notebooks/`.

* O tratamento de dados teve seu início na renomeação de colunas, onde todas foram padronizadas para a escrita *snake_case*;
* Após isso, os tipos de dados das colunas `invoice_date` e `customer_id` foram corrigidos. Este último só foi finalizado posteriormente, para preservar melhor os dados;
* As duplicatas exatas foram removidas;
* Os valores nulos em `description` foram tratados com preenchimento de "Não Informado". Em `customer_id` as
135.037 linhas com valores nulos foram removidas, representando uma receita de £1.447.487,53;
* Os valores incorretos e inválidos, localizados nas colunas `invoice_no`, `country`, `stock_code`, `quantity` e `unit_price` tiveram suas linhas removidas;
* Os nomes de países, coluna `country` foram padronizados;
* Ademais, uma coluna nova chamada `total_price` foi criada para servir de ajuda no cálculo do faturamento;
* Por fim, o dataframe com as correções foi salvo como `database_clean.parquet`, na pasta `data/processed/`.

> O formato .parquet foi o utilizado para fins de eficiência de conjuntos de dados.

---

Finalizado o tratamento de dados, o projeto seguiu para a elaboração do modelo RFM. O qual foi realizado no arquivo `rfm_operation.ipynb`, que gerou o arquivo `database_rfm.parquet`.
Tal modelo se faz por 3 indicadores:

- **R (recency/recência):** mede a quanto tempo o cliente fez a última compra. Tendo o dia de referência como 10/12/2011;
- **F (frequency/frequência):** mede quantas vezes o cliente comprou, no período analisado, desde sua primeira compra até a última;
- **M (monetary/monetário):** mede o faturamento gerado pelo cliente.

Todos foram feitos sob a regra de quintis, divididos em 5 grupos e numerados de 1 a 5, quanto melhor o desempenho, maior a pontuação.

A partir disso, os clientes foram divididos nas categorias:
- **Campeões:** compram recentemente, com frequência e geram a maior receita;
- **Clientes fiéis:** compram com alta regularidade e mantêm um bom ritmo de retorno;
- **Potenciais fiéis:** compraram recentemente, e já realizaram mais de um pedido;
- **Novos clientes:** realizaram a primeira compra muito recentemente, sendo um rosto novo;
- **Em atenção:** clientes com recência mediana, que está diminuindo;
- **Em risco:** clientes frequentes ou com alto valor gasto que não fazem compras há muito tempo;
- **Hibernando:** última compra há muito tempo, baixa frequência e receita gerada.

> Ambos os arquivos .parquet podem ser gerados com a base de dados do Kaggle, através do script `prepare_database.py`. Entretanto, o arquivo do Kaggle deve estar com o nome padrão e na pasta `data/raw/`. Mais detalhes no próprio arquivo script.

[↑ Voltar ao topo](#índice)

---

## Perguntas de Negócio e Insights

Esse projeto buscou responder à 3 perguntas de negócio, as quais têm sua metodologia registrada no arquivo `business_questions.ipynb`. Veja as perguntas abaixo.

### Quanto da receita total está concentrada nos _Campeões_ e quanto dinheiro está parado nos perfis _Em risco_ e _Em atenção_?

R - Cerca de 65,31% (equivalente a £5.703.797,41) da receita total está apenas nos _Campeões_, enquanto _Em risco_ e _Em atenção_ somam 15,24% (equivalente a £1.330.652,45).
O que apresenta um cenário preocupante, por ter clientes _Em risco_ com uma porcentagem significativa da receita.
A fim de solucionar isso, uma campanha de reativação de clientes poderia ser feita para os clientes _Em risco_, a fim de trazê-los como compradores novamente. Enquanto para _Potenciais fiéis_ e _Clientes fiéis_, uma estratégia de *cross-sell* poderia ser adotada, para incentivá-los a comprarem mais.

### Como os segmentos de maior valor (_Campeões_ e _Clientes fiéis_) se distribuem entre o Reino Unido e os mercados internacionais?

R - O Reino Unido concentra 91,37% dos clientes VIP (1.323 clientes) e 81,67% da receita gerada por eles. Os mercados internacionais representam apenas 8,63% dos clientes VIP, mas respondem por 18,33% da receita — indicando pedidos médios bem maiores fora do país.

Entre os mercados externos, França (35 clientes; 2,27% da receita VIP) e Alemanha (33 clientes; 2,33% da receita VIP) lideram em quantidade de clientes. Por outro lado, três países chamam atenção pela receita concentrada em pouquíssimos compradores:

- Holanda: 3 clientes — 4,29% da receita VIP (£281.112,29)
- Irlanda: 2 clientes — 3,86% da receita VIP (£252.721,91)
- Austrália: 3 clientes — 2,04% da receita VIP (£133.660,14)

Uma ideia nesse cenário seria estruturar ações comerciais B2B/atacado nos mercados internacionais de alto ticket e proteger a retenção dessas contas estratégicas.

### Qual é a proporção de _Novos clientes_ em relação aos segmentos _Em atenção_ e _Em risco_, e quais diferenças comportamentais diferenciam _Potenciais fiéis_ dos grupos de abandono?

R - Entre esses três segmentos, _Novos clientes_ somam apenas 140 (10,09%), contra 516 (37,18%) _Em atenção_ e 732 (52,74%) _Em risco_ — aproximadamente 8,9 clientes esfriando ou em risco para cada novo comprador.

Na análise por pedido, _Em risco_ ainda mantém alto ticket médio e volume de itens por compra, mas apresenta menor diversidade média de produtos por pedido (20,31 SKUs). Quanto aos _Novos clientes_, esses compram em menor valor (£349,76), porém com boa variedade de itens (23,28 SKUs/pedido) — próxima à dos _Potenciais fiéis_ (24,55 SKUs/pedido), que saltam para £503,51 de ticket médio.

Segundo isso, o ideal seria combinar a aquisição de novos compradores com réguas de retenção após a primeira compra (incentivando retorno rápido e aumento gradual do ticket médio via kits e ofertas de variedade), para assim acelerar a migração de _Novos clientes_ para _Potenciais fiéis_.

[↑ Voltar ao topo](#índice)

---

## Demonstração do Dashboard

O Dashboard produzido está disponível online através do Streamlit Community Cloud, no link abaixo.

[Veja o Dashboard online aqui.](https://edvaldo-rfm-analysis-online-retail.streamlit.app/)

Abaixo seguem registros visuais do dashboard

<img src="./images/demo_dashboard.gif"
     alt="Demonstração do dashboard"
     width="600"
     title="Demonstração do dashboard">

<img src="./images/01_visao_geral_kpis.png" 
     alt="Imagem inicial do projeto"
     width="600"
     title="Visão geral dos KPIs">

<img src="./images/02_panorama_rfm.png"
     alt="Panorama do RFM"
     width="600"
     title="Panorama da análise RFM">

<img src="./images/03_resumo_segmento.png"
     alt="Resumo por segmento"
     width="600"
     title="Resumo dos segmentos de clientes">

<img src="./images/04_pergunta_1.png"
     alt="Imagem pergunta 1"
     width="600"
     title="Resultado da pergunta 1">

<img src="./images/05_pergunta_2.png"
     alt="Imagem pergunta 2"
     width="600"
     title="Resultado da pergunta 2">

<img src="./images/06_pergunta_3.1.png"
     alt="Imagem pergunta 3.1"
     width="600"
     title="Primeira parte da pergunta 3">

<img src="./images/07_pergunta_3.2.png"
     alt="Imagem pergunta 3.2"
     width="600"
     title="Segunda parte da pergunta 3">

[↑ Voltar ao topo](#índice)

---

## Estrutura do Repositório

```
rfm-analysis-online-retail/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│
├── src/
│
├── images/
│
├── app.py
├── .gitignore
├── README.md
└── requirements.txt
```

Resumo de cada parte do projeto rfm-analysis-online-retail:
* _data/_, _raw/_ e _processed/_: pastas de dados, separadas entre dados brutos (raw, o inicial retirado do Kaggle) e processados (processed, onde ficam as bases de dados refinadas);

* _notebooks/_: pasta para os arquivos Jupyter Notebook (.ipynb);

* _src/_: pasta para os scripts em python, neste caso, o script que prepara as bases de dados finais;

* _images/_: pasta para as imagens e vídeos do projeto;

* _app.py_: arquivo para a execução do Streamlit;

* _.gitignore_: padrão de projeto, para separar os dados que não serão enviados ao GitHub;

* _README.md_: padrão de projeto, para registrar a documentação;

* _requirements.txt_: padrão de projeto, para registrar as bibliotecas e frameworks utilizados.

[↑ Voltar ao topo](#índice)

---

## Tecnologias Utilizadas

Neste projetos, foram utilizadas:
*  Python v.3.13.5
*  Python (extensão do VS Code, v2026.14.0)
*  Jupyter Notebooks (com extensão do VS Code, v2025.9.1)
* Pandas v.3.1.2
* NumPy v.2.5.5
* Plotly v.7.2.0
* Streamlit v.1.68.0
* PyArrow v.26.0.1

[↑ Voltar ao topo](#índice)

---

## Como Executar

### Pré-requisitos

- **Git** instalado
- **Python 3** instalado (recomendado `3.10+`)

### 1. Clonar o repositório

```bash
git clone https://github.com/edvaldo-f/rfm-analysis-online-retail.git
cd rfm-analysis-online-retail
```

### 2. Criar e ativar o ambiente virtual

```bash
python -m venv .venv
```

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Executar o dashboard localmente

Os arquivos já processados (`database_clean.parquet` e `database_rfm.parquet`) acompanham o repositório em `data/processed/`, portanto não é necessário baixar a base bruta apenas para visualizar o dashboard:

```bash
streamlit run app.py
```

O aplicativo será aberto automaticamente no navegador padrão (normalmente em `http://localhost:8501`).

### 5. Reprocessar os dados do zero (opcional)

Caso deseje reproduzir toda a etapa de limpeza e cálculo RFM a partir da base original:

1. Baixe o **Online Retail Dataset** no Kaggle:  
   `https://www.kaggle.com/datasets/ulrikthygepedersen/online-retail-dataset`
2. Salve o arquivo CSV em `data/raw/` com o nome exato **`online_retail.csv`**.
3. Execute o script de preparação:
   ```bash
   python src/prepare_database.py
   ```
4. Os arquivos `database_clean.parquet` e `database_rfm.parquet` serão regenerados em `data/processed/`. Em seguida, execute `streamlit run app.py` para abrir o dashboard com os dados reprocessados.

[↑ Voltar ao topo](#índice)

---

## Contato

* [LinkedIn](https://www.linkedin.com/in/edvaldo-neto-dados)
* [Email](mailto:edvaldo.fa.neto@gmail.com)
* [GitHub](https://github.com/edvaldo-f)

[↑ Voltar ao topo](#índice)
