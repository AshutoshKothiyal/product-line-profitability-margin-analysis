import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# -------------------------------------------------------
# Page Configuration
# -------------------------------------------------------

st.set_page_config(
    page_title="Nassau Candy Profitability Dashboard",
    page_icon="📊",
    layout="wide"
)

# -------------------------------------------------------
# Load Data
# -------------------------------------------------------

@st.cache_data
def load_data():

    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_FILE = BASE_DIR / "data" / "processed" / "processed_sales_data.csv"
    df = pd.read_csv(DATA_FILE) 

    df["Order Date"] = pd.to_datetime(df["Order Date"])
    df["Ship Date"] = pd.to_datetime(df["Ship Date"])

    # Remove invalid rows
    df = df[df["Sales"] > 0]
    df = df[df["Cost"] >= 0]

    # Fill missing Units
    df["Units"] = df["Units"].fillna(1)

    # Standardize text columns
    df["Division"] = df["Division"].str.strip()
    df["Product Name"] = df["Product Name"].str.strip()

    # Calculated Columns
    df["Gross Margin"] = (
        (df["Gross Profit"] / df["Sales"]) * 100
    ).round(2)

    df["Profit Per Unit"] = (
        df["Gross Profit"] / df["Units"]
    ).round(2)

    total_sales = df["Sales"].sum()
    total_profit = df["Gross Profit"].sum()

    df["Revenue Contribution"] = (
        df["Sales"] / total_sales * 100
    ).round(2)

    df["Profit Contribution"] = (
        df["Gross Profit"] / total_profit * 100
    ).round(2)

    return df


df = load_data()

# -------------------------------------------------------
# Sidebar
# -------------------------------------------------------

st.sidebar.title("Filters")

division_list = sorted(
    df["Division"].unique().tolist()
)

selected_divisions = st.sidebar.multiselect(
    "Division",
    division_list,
    default=division_list
)

product_search = st.sidebar.text_input(
    "Search Product"
)

margin_threshold = st.sidebar.slider(
    "Minimum Gross Margin (%)",
    0,
    100,
    0
)

date_mode = st.sidebar.radio(
    "Date Filter",
    [
        "All Dates",
        "Custom Date Range"
    ]
)

filtered_df = df.copy()

filtered_df = filtered_df[
    filtered_df["Division"].isin(selected_divisions)
]

if product_search:

    filtered_df = filtered_df[
        filtered_df["Product Name"]
        .str.contains(
            product_search,
            case=False,
            na=False
        )
    ]

filtered_df = filtered_df[
    filtered_df["Gross Margin"] >= margin_threshold
]

if date_mode == "Custom Date Range":

    col1, col2 = st.sidebar.columns(2)

    start_date = col1.date_input(
        "Start Date",
        value=df["Order Date"].min()
    )

    end_date = col2.date_input(
        "End Date",
        value=df["Order Date"].max()
    )

    filtered_df = filtered_df[
        (
            filtered_df["Order Date"]
            >= pd.to_datetime(start_date)
        )
        &
        (
            filtered_df["Order Date"]
            <= pd.to_datetime(end_date)
        )
    ]

if filtered_df.empty:

    st.warning(
        "No records available for selected filters."
    )

    st.stop()

# -------------------------------------------------------
# Dashboard Title
# -------------------------------------------------------

st.title(
    "Nassau Candy Profitability Dashboard"
)

st.write(
    "Product Line Profitability & Margin Performance Analysis"
)

st.divider()

# -------------------------------------------------------
# KPI Cards
# -------------------------------------------------------

total_sales = filtered_df["Sales"].sum()

gross_profit = filtered_df["Gross Profit"].sum()

average_margin = filtered_df["Gross Margin"].mean()

profit_per_unit = filtered_df["Profit Per Unit"].mean()

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Sales",
    f"${total_sales:,.2f}"
)

col2.metric(
    "Gross Profit",
    f"${gross_profit:,.2f}"
)

col3.metric(
    "Average Margin",
    f"{average_margin:.2f}%"
)

col4.metric(
    "Profit / Unit",
    f"${profit_per_unit:.2f}"
)

st.divider()

# -------------------------------------------------------
# Business Insights
# -------------------------------------------------------

st.subheader("Business Insights")

top_sales_product = (
    filtered_df
    .groupby("Product Name")["Sales"]
    .sum()
    .idxmax()
)

top_profit_product = (
    filtered_df
    .groupby("Product Name")["Gross Profit"]
    .sum()
    .idxmax()
)

top_margin_product = (
    filtered_df
    .groupby("Product Name")["Gross Margin"]
    .mean()
    .idxmax()
)

best_division = (
    filtered_df
    .groupby("Division")["Gross Profit"]
    .sum()
    .idxmax()
)

left, right = st.columns(2)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Highest Revenue Product",
    top_sales_product
)

col2.metric(
    "Highest Profit Product",
    top_profit_product
)

col3.metric(
    "Highest Margin Product",
    top_margin_product
)

col4.metric(
    "Best Division",
    best_division
)

# -------------------------------------------------------
# Division Dashboard
# -------------------------------------------------------

left_chart, right_chart = st.columns(2)

with left_chart:

    division_sales = (
        filtered_df
        .groupby("Division", as_index=False)
        ["Sales"]
        .sum()
        .sort_values(
            "Sales",
            ascending=False
        )
    )

    fig = px.bar(
        division_sales,
        x="Division",
        y="Sales",
        color="Division",
        title="Sales by Division"
    )

    fig.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with right_chart:

    division_compare = (
        filtered_df
        .groupby("Division", as_index=False)
        [["Sales", "Gross Profit"]]
        .sum()
    )

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            name="Sales",
            x=division_compare["Division"],
            y=division_compare["Sales"]
        )
    )

    fig.add_trace(
        go.Bar(
            name="Gross Profit",
            x=division_compare["Division"],
            y=division_compare["Gross Profit"]
        )
    )

    fig.update_layout(
        title="Revenue vs Gross Profit",
        barmode="group"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# -------------------------------------------------------
# Margin Distribution by Division
# -------------------------------------------------------

st.subheader(
    "Margin Distribution by Division"
)

division_margin = (
    filtered_df
    .groupby("Division", as_index=False)
    ["Gross Margin"]
    .mean()
)

fig = px.bar(
    division_margin,
    x="Division",
    y="Gross Margin",
    color="Division",
    text_auto=".2f",
    title="Average Gross Margin"
)

fig.update_layout(
    showlegend=False
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()
# -------------------------------------------------------
# Product Profitability Overview
# -------------------------------------------------------

st.subheader("Product Profitability Overview")

product_summary = (
    filtered_df
    .groupby("Product Name", as_index=False)
    .agg({
        "Sales": "sum",
        "Gross Profit": "sum",
        "Gross Margin": "mean",
        "Profit Per Unit": "mean",
        "Revenue Contribution": "sum",
        "Profit Contribution": "sum"
    })
)

leaderboard = product_summary.sort_values(
    "Gross Profit",
    ascending=False
)

leaderboard = leaderboard[
    [
        "Product Name",
        "Sales",
        "Gross Profit",
        "Gross Margin",
        "Profit Per Unit",
        "Revenue Contribution",
        "Profit Contribution"
    ]
]

st.dataframe(
    leaderboard,
    use_container_width=True,
    height=400
)

st.divider()

# -------------------------------------------------------
# Top Products
# -------------------------------------------------------

left_chart, right_chart = st.columns(2)

with left_chart:

    top_sales = (
        product_summary
        .sort_values(
            "Sales",
            ascending=False
        )
        .head(10)
    )

    fig = px.bar(
        top_sales,
        x="Sales",
        y="Product Name",
        orientation="h",
        color="Sales",
        title="Top 10 Products by Sales"
    )

    fig.update_layout(
        yaxis=dict(
            categoryorder="total ascending"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with right_chart:

    top_profit = (
        product_summary
        .sort_values(
            "Gross Profit",
            ascending=False
        )
        .head(10)
    )

    fig = px.bar(
        top_profit,
        x="Gross Profit",
        y="Product Name",
        orientation="h",
        color="Gross Profit",
        title="Top 10 Products by Gross Profit"
    )

    fig.update_layout(
        yaxis=dict(
            categoryorder="total ascending"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.divider()

# -------------------------------------------------------
# Product Margin Leaderboard
# -------------------------------------------------------

st.subheader("Product Margin Leaderboard")

margin_table = (
    product_summary
    .sort_values(
        "Gross Margin",
        ascending=False
    )
)

st.dataframe(
    margin_table[
        [
            "Product Name",
            "Gross Margin",
            "Profit Per Unit",
            "Revenue Contribution",
            "Profit Contribution"
        ]
    ],
    use_container_width=True
)

st.divider()

# -------------------------------------------------------
# Product Performance Categories
# -------------------------------------------------------

st.subheader("Product Performance Categories")

performance = product_summary.copy()

sales_median = performance["Sales"].median()
profit_median = performance["Gross Profit"].median()
margin_median = performance["Gross Margin"].median()

high_sales_low_margin = performance[
    (performance["Sales"] >= sales_median) &
    (performance["Gross Margin"] < margin_median)
]

low_sales_low_profit = performance[
    (performance["Sales"] < sales_median) &
    (performance["Gross Profit"] < profit_median)
]

col1, col2 = st.columns(2)

with col1:

    st.markdown("### High Sales - Low Margin")

    st.dataframe(
        high_sales_low_margin,
        use_container_width=True
    )

with col2:

    st.markdown("### Low Sales - Low Profit")

    st.dataframe(
        low_sales_low_profit,
        use_container_width=True
    )

st.divider()

# -------------------------------------------------------
# Profit Contribution Analysis
# -------------------------------------------------------

left_chart, right_chart = st.columns(2)

with left_chart:

    fig = px.pie(
        product_summary,
        values="Profit Contribution",
        names="Product Name",
        hole=0.45,
        title="Profit Contribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with right_chart:

    fig = px.pie(
        product_summary,
        values="Revenue Contribution",
        names="Product Name",
        hole=0.45,
        title="Revenue Contribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.divider()

# -------------------------------------------------------
# Average Margin by Product
# -------------------------------------------------------

margin_chart = (
    product_summary
    .sort_values(
        "Gross Margin",
        ascending=False
    )
)

fig = px.bar(
    margin_chart,
    x="Product Name",
    y="Gross Margin",
    color="Gross Margin",
    title="Average Gross Margin by Product"
)

fig.update_layout(
    xaxis_title="Product",
    yaxis_title="Gross Margin (%)"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()
# -------------------------------------------------------
# Cost vs Margin Diagnostics
# -------------------------------------------------------

st.subheader("Cost vs Margin Diagnostics")

cost_analysis = (
    filtered_df
    .groupby("Product Name", as_index=False)
    .agg({
        "Sales": "sum",
        "Cost": "sum",
        "Gross Profit": "sum",
        "Gross Margin": "mean"
    })
)

fig = px.scatter(
    cost_analysis,
    x="Cost",
    y="Sales",
    size="Gross Profit",
    color="Gross Margin",
    text="Product Name",
    hover_name="Product Name",
    title="Cost vs Sales Scatter Plot"
)

fig.update_traces(
    textposition="top center",
    marker=dict(size=15)
)

fig.update_layout(
    xaxis_title="Total Cost",
    yaxis_title="Total Sales",
    height=650
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()

# -------------------------------------------------------
# Margin Risk Flags
# -------------------------------------------------------

st.subheader("Margin Risk Flags")

risk_table = cost_analysis.copy()

def get_risk(margin):

    if margin < 15:
        return "High"

    elif margin < 30:
        return "Medium"

    return "Low"

risk_table["Risk Level"] = (
    risk_table["Gross Margin"]
    .apply(get_risk)
)

risk_table = risk_table.sort_values(
    ["Risk Level", "Gross Margin"]
)

st.dataframe(
    risk_table,
    use_container_width=True,
    height=350
)

st.divider()

# -------------------------------------------------------
# Recommended Business Actions
# -------------------------------------------------------

st.subheader("Recommended Actions")

recommend_df = risk_table.copy()

def recommendation(row):

    if row["Gross Margin"] < 15:
        return "Review Pricing"

    if row["Cost"] > row["Sales"] * 0.80:
        return "Negotiate Manufacturing Cost"

    if row["Sales"] < recommend_df["Sales"].median():
        return "Review Product Portfolio"

    return "Healthy Product"

recommend_df["Recommendation"] = (
    recommend_df
    .apply(
        recommendation,
        axis=1
    )
)

st.dataframe(
    recommend_df[
        [
            "Product Name",
            "Gross Margin",
            "Risk Level",
            "Recommendation"
        ]
    ],
    use_container_width=True,
    height=350
)

st.divider()

# -------------------------------------------------------
# Dependency Indicator
# -------------------------------------------------------

st.subheader("Dependency Indicators")

top5_sales = (
    product_summary
    .sort_values(
        "Sales",
        ascending=False
    )
    .head(5)
)

dependency = (
    top5_sales["Sales"].sum()
    /
    product_summary["Sales"].sum()
) * 100

col1, col2 = st.columns(2)

col1.metric(
    "Top 5 Revenue Dependency",
    f"{dependency:.2f}%"
)

if dependency >= 70:

    col2.error(
        "High dependency on a small number of products."
    )

elif dependency >= 50:

    col2.warning(
        "Moderate dependency detected."
    )

else:

    col2.success(
        "Revenue is well distributed."
    )

st.divider()

# -------------------------------------------------------
# Margin Volatility
# -------------------------------------------------------

st.subheader("Margin Volatility")

margin_trend = filtered_df.copy()

margin_trend["Month"] = (
    margin_trend["Order Date"]
    .dt.to_period("M")
    .astype(str)
)

volatility = (
    margin_trend
    .groupby("Month", as_index=False)
    ["Gross Margin"]
    .std()
)

volatility.rename(
    columns={
        "Gross Margin":"Margin Volatility"
    },
    inplace=True
)

fig = px.line(
    volatility,
    x="Month",
    y="Margin Volatility",
    markers=True,
    title="Monthly Margin Volatility"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()
# -------------------------------------------------------
# Revenue Pareto Analysis
# -------------------------------------------------------

st.subheader("Revenue Pareto Analysis")

revenue = (
    product_summary
    .sort_values("Sales", ascending=False)
    .copy()
)

revenue["Revenue %"] = (
    revenue["Sales"]
    /
    revenue["Sales"].sum()
) * 100

revenue["Cumulative Revenue %"] = (
    revenue["Revenue %"]
    .cumsum()
)

fig = go.Figure()

fig.add_trace(
    go.Bar(
        x=revenue["Product Name"],
        y=revenue["Sales"],
        name="Revenue"
    )
)

fig.add_trace(
    go.Scatter(
        x=revenue["Product Name"],
        y=revenue["Cumulative Revenue %"],
        mode="lines+markers",
        name="Cumulative %",
        yaxis="y2"
    )
)

fig.update_layout(
    title="Revenue Pareto Chart",
    yaxis_title="Revenue",
    yaxis2=dict(
        overlaying="y",
        side="right",
        title="Cumulative %",
        range=[0,100]
    )
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()
revenue_80 = revenue[
    revenue["Cumulative Revenue %"] <= 80
]

st.info(
    f"{len(revenue_80)} products contribute approximately 80% of total revenue."
)

# -------------------------------------------------------
# Profit Pareto Analysis
# -------------------------------------------------------

st.subheader("Profit Pareto Analysis")

profit = (
    product_summary
    .sort_values(
        "Gross Profit",
        ascending=False
    )
    .copy()
)

profit["Profit %"] = (
    profit["Gross Profit"]
    /
    profit["Gross Profit"].sum()
) * 100

profit["Cumulative Profit %"] = (
    profit["Profit %"]
    .cumsum()
)

fig = go.Figure()

fig.add_trace(
    go.Bar(
        x=profit["Product Name"],
        y=profit["Gross Profit"],
        name="Profit"
    )
)

fig.add_trace(
    go.Scatter(
        x=profit["Product Name"],
        y=profit["Cumulative Profit %"],
        mode="lines+markers",
        name="Cumulative %",
        yaxis="y2"
    )
)

fig.update_layout(
    title="Profit Pareto Chart",
    yaxis_title="Gross Profit",
    yaxis2=dict(
        overlaying="y",
        side="right",
        title="Cumulative %",
        range=[0,100]
    )
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()

profit_80 = profit[
    profit["Cumulative Profit %"] <= 80
]

st.info(
    f"{len(profit_80)} products contribute approximately 80% of total profit."
)

# -------------------------------------------------------

# Region Congestion Risk

# -------------------------------------------------------
st.subheader("Regional Congestion Risk")

region_orders = (
    filtered_df
    .groupby("Region", as_index=False)
    .agg({
        "Order ID":"count",
        "Sales":"sum",
        "Gross Profit":"sum"
    })
)

region_orders.rename(
    columns={
        "Order ID":"Orders"
    },
    inplace=True
)

region_orders = region_orders.sort_values(
    "Orders",
    ascending=False
)

st.dataframe(
    region_orders,
    use_container_width=True
)

highest = region_orders.iloc[0]

st.warning(
    f"{highest['Region']} has the highest order concentration ({highest['Orders']} orders). This region may require additional logistics monitoring."
)

st.divider()

# -------------------------------------------------------
# Complete Product Dataset
# -------------------------------------------------------

st.subheader("Complete Product Dataset")

display_df = filtered_df.copy()

cols = display_df.columns.tolist()

cols.remove("Product Name")

cols.insert(
    0,
    "Product Name"
)

display_df = display_df[cols]

st.dataframe(
    display_df,
    use_container_width=True,
    height=500
)

st.divider()

# -------------------------------------------------------
# Download Filtered Dataset
# -------------------------------------------------------

csv = (
    display_df
    .to_csv(index=False)
    .encode("utf-8")
)

st.download_button(
    "Download Filtered Dataset",
    csv,
    "filtered_sales_data.csv",
    "text/csv"
)

st.divider()
# -------------------------------------------------------
# Business Recommendations
# -------------------------------------------------------

st.subheader("Business Recommendations")

recommendations = []

# Lowest Margin Product
lowest_margin = (
    product_summary
    .sort_values("Gross Margin")
    .iloc[0]
)

recommendations.append(
    f"Review the pricing strategy for '{lowest_margin['Product Name']}' as it has the lowest average gross margin ({lowest_margin['Gross Margin']:.2f}%)."
)

# Highest Profit Product
highest_profit = (
    product_summary
    .sort_values(
        "Gross Profit",
        ascending=False
    )
    .iloc[0]
)

recommendations.append(
    f"Maintain inventory availability for '{highest_profit['Product Name']}' because it contributes the highest overall profit."
)

# Highest Revenue Product
highest_sales = (
    product_summary
    .sort_values(
        "Sales",
        ascending=False
    )
    .iloc[0]
)

recommendations.append(
    f"'{highest_sales['Product Name']}' generates the highest sales revenue and should remain a strategic product."
)

# Best Division
division_summary = (
    filtered_df
    .groupby("Division", as_index=False)
    .agg({
        "Sales":"sum",
        "Gross Profit":"sum",
        "Gross Margin":"mean"
    })
)

best_division = (
    division_summary
    .sort_values(
        "Gross Profit",
        ascending=False
    )
    .iloc[0]
)

recommendations.append(
    f"The '{best_division['Division']}' division delivers the strongest financial performance and should continue receiving investment."
)

# Weak Division
weak_division = (
    division_summary
    .sort_values(
        "Gross Margin"
    )
    .iloc[0]
)

recommendations.append(
    f"The '{weak_division['Division']}' division has the lowest average margin and requires pricing or sourcing improvements."
)

# Margin Risk
high_risk_products = (
    risk_table[
        risk_table["Risk Level"] == "High"
    ]
)

count = len(high_risk_products)

if count > 0:

    if count == 1:
        recommendations.append(
            "1 product falls into the High Risk margin category and should be reviewed immediately."
        )
    else:
        recommendations.append(
            f"{count} products fall into the High Risk margin category and should be reviewed immediately."
        )
# Revenue Dependency
if dependency > 70:

    recommendations.append(
        "The company is highly dependent on a small number of products. Diversifying the product portfolio is recommended."
    )

elif dependency > 50:

    recommendations.append(
        "Revenue concentration is moderate. Monitor dependency regularly."
    )

else:

    recommendations.append(
        "Revenue is well distributed across products."
    )

for rec in recommendations:

    st.write("•", rec)

st.divider()

# -------------------------------------------------------
# Dashboard Summary
# -------------------------------------------------------

st.subheader("Dashboard Summary")

summary1, summary2 = st.columns(2)

with summary1:

    st.write(
        f"Total Products Analysed : **{display_df['Product Name'].nunique()}**"
    )

    st.write(
        f"Total Orders : **{display_df['Order ID'].nunique()}**"
    )

    st.write(
        f"Total Sales : **${total_sales:,.2f}**"
    )

    st.write(
        f"Total Gross Profit : **${gross_profit:,.2f}**"
    )

with summary2:

    st.write(
        f"Average Gross Margin : **{average_margin:.2f}%**"
    )

    st.write(
        f"Average Profit Per Unit : **${profit_per_unit:.2f}**"
    )

    st.write(
        f"Divisions Analysed : **{display_df['Division'].nunique()}**"
    )

    st.write(
        f"Regions Covered : **{display_df['Region'].nunique()}**"
    )
    st.write(
    f"High Risk Products : **{len(high_risk_products)}**"
)

st.divider()

# -------------------------------------------------------
# Factory Information
# -------------------------------------------------------

st.subheader("Factory Information")

factory_df = pd.DataFrame({

    "Factory":[
        "Lot's O' Nuts",
        "Wicked Choccy's",
        "Sugar Shack",
        "Secret Factory",
        "The Other Factory"
    ],

    "Latitude":[
        32.881893,
        32.076176,
        48.119140,
        41.446333,
        35.117500
    ],

    "Longitude":[
        -111.768036,
        -81.088371,
        -96.181150,
        -90.565487,
        -89.971107
    ]

})

st.dataframe(
    factory_df,
    use_container_width=True
)

st.divider()

# -------------------------------------------------------
# Product Factory Mapping
# -------------------------------------------------------

st.subheader("Products and Factory Mapping")

factory_mapping = pd.DataFrame({

    "Division":[
        "Chocolate","Chocolate","Chocolate",
        "Chocolate","Chocolate",
        "Sugar","Sugar","Sugar","Sugar",
        "Other",
        "Sugar","Sugar",
        "Other","Other","Other"
    ],

    "Product Name":[
        "Wonka Bar - Nutty Crunch Surprise",
        "Wonka Bar - Fudge Mallows",
        "Wonka Bar -Scrumdiddlyumptious",
        "Wonka Bar - Milk Chocolate",
        "Wonka Bar - Triple Dazzle Caramel",
        "Laffy Taffy",
        "SweeTARTS",
        "Nerds",
        "Fun Dip",
        "Fizzy Lifting Drinks",
        "Everlasting Gobstopper",
        "Hair Toffee",
        "Lickable Wallpaper",
        "Wonka Gum",
        "Kazookles"
    ],

    "Factory":[
        "Lot's O' Nuts",
        "Lot's O' Nuts",
        "Lot's O' Nuts",
        "Wicked Choccy's",
        "Wicked Choccy's",
        "Sugar Shack",
        "Sugar Shack",
        "Sugar Shack",
        "Sugar Shack",
        "Sugar Shack",
        "Secret Factory",
        "The Other Factory",
        "Secret Factory",
        "Secret Factory",
        "The Other Factory"
    ]

})

st.dataframe(
    factory_mapping,
    use_container_width=True
)

st.divider()

# -------------------------------------------------------
# About Dashboard
# -------------------------------------------------------

st.subheader("About")

st.write("""
This dashboard was developed to analyse the profitability and
financial performance of Nassau Candy's product portfolio.

The dashboard helps decision makers to:

• Identify high-profit and high-margin products

• Detect products requiring pricing review

• Compare division-wise profitability

• Analyse revenue and profit contribution

• Monitor regional sales concentration

• Evaluate cost structure and margin risk

• Support data-driven business decisions
""")
st.divider()

st.caption(
    "Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor | Unified Mentor Project"
)