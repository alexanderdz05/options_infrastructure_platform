# FQE Options Infrastructure Platform
## Project Overview
The FQE Options Infrastructure Platform will be a centralized platform for accessing, collecting, and analyzing options market data.

The main goal is to make options data easier for FQE members to use for quantitative research. Instead of every researcher having to find a market data provider, learn its API, clean and standardize the data, and build their own data pipeline, the platform will handle this infrastructure for them.

A researcher should be able to use the platform to find the options data they need, collect live market data, retrieve historical data, download datasets, or access the same data programmatically through a simple API.

The platform will initially use synthentic market data, but it will be designed to remain independent of any individual datan provider. This will allow the synthethic data generator to eventually be replaced or supplemented by another data source without changing how researchers interact with the platform.

## User Experience
The platform will center around an options data explorer.

A researcher will first select an underlying asset such as SPY, AAPL, or NVDA. They will then be able to specify the options data they are interested in, including parameters such as:
<ul>
    <li>Expiration date</li>
    <li>Strike price or strike range</li>
    <li>Calls and/or puts</li>
    <li>Historical time period</li>
    <li>Live or historical data</li>
</ul>

The platform will retrieve and standardize the requested information before presenting it to the researcher.

For live data, the user will be able to start a data collection session for selected options. As new market information becomes available, the platform will continuously receive and store observations. This allows the platform to gradually build datasets from live market activity rather than only displaying the latest quote.

For historical research, users will be able to request previously available options data for a selected period.

## Data Explorer
The Data Explorer will provide a simple interface for viewing options data.

Rather than exposing the raw format returned by a market data provider, the platform will organize information into a consistent structure.

Users should be able to view information such as:

<ul>
    <li>Underlying symbol and price</li>
    <li>Option contract</li>
    <li>Expiration</li>
    <li>Strike price</li>
    <li>Call or put</li>
    <li>Bid and ask</li>
    <li>Bid and ask size</li>
    <li>Market price</li>
    <li>Volume and open interest (if available)</li>
    <li>Implied volatility</li>
    <li>Greeks</li>
    <li>Timestamp</li>
</ul>

For live datasets, the interface will display the most recent state of the selected contracts while the underlying infrastructure continues collecting new observations.

## Dataset Downloads
One of the main purposes of the platform will be making options datasets easily accessible. Researchers will be able to select the options data they need and export the resulting dataset as a CSV file.

For example, a researcher could request:

> SPY options from October 1 through October 5, for strikes between $650 and $700.

The platform would produce a standardized dataset that could immediately be loaded into tools such as Python, R, Excel, or other research environments. This allows researchers to spend more time analyzing data rather than collecting and cleaning it.

## Custom Options API
In addition to the web interface, the platform will provide its own API. This will allow researchers to access the same standardized options data directly from their programs.

Instead of researchers needing to learn the API of the underlying market data provider, they will interact with a simpler custom API.

For example, researchers could request:

<ul>
    <li>Current option chains</li>
    <li>Individual option contracts</li>
    <li>Historical options data</li>
    <li>Collected datasets</li>
    <li>Calculated analytics</li>
</ul>

Simple documentation and examples will be provided so that an FQE member can quickly connect their project to the platform. The custom API will act as a stable interface between researchers and the underlying market data infrastructure.

---
## Market Data Independence
A major design goal of the project is to avoid making the platform dependent on a single market data provider.

The initial implementation will use a synthetic data generator because it provides accessible options market data that is suitable and data compliant for developing the platform. This includes indicative streaming options data as well as historical options data. However, researchers using the platform should not need to know that the underlying provider. All incoming data will eventually be converted into a common format used by the platform.

This means that if FQE later gains access to a different or higher-quality market data source, a new provider can be added without requiring researchers to change their existing projects or API usage. This also prevents the long-term usefulness of the project from depending on the limitations of Alpaca's free data.

## Options Analytics
The platform will also provide a basic options analytics environment. The initial analytics functionality will focus on commonly used option calculations, including:

<ul>
    <li>Black-Scholes theoretical pricing</li>
    <li>Implied volatility</li>
    <li>Delta</li>
    <li>Gamma</li>
    <li>Theta</li>
    <li>Vega</li>
    <li>Rho</li>
</ul>

Researchers will be able to compare current market prices with theoretical prices and modify assumptions such as volatility, underlying price, or interest rates to see how the theoretical value of an option changes. The purpose of this functionality is not to recommend trades. Instead, it provides researchers with tools for studying option behavior and testing quantitative ideas.

## Pricing Models (maybe)
The platform should eventually support multiple option pricing models. Black-Scholes will serve as the initial model, but the platform (hopefully) will be designed so that additional models can be introduced later.

Potential future models could include:

<ul>
    <li>Binomial option pricing</li>
    <li>Monte Carlo pricing</li>
    <li>Heston stochastic volatility</li>
    <li>Models developed by FQE researchers (maybe?)</li>
</ul>

The long-term goal is to define a common pricing model interface so that researchers can experiment with different models while using the same underlying market data.

Determining how custom models can be used here is still being determined.

## MVP Scope
The first usable version of the platform will focus on the core research workflow.

The MVP should allow a researcher to select an underlying asset and desired option contracts, retrieve historical options data, collect selected live options data, explore the resulting data, and export it as a standardized CSV. The platform should also expose this information through a simple API so that researchers can access the data programmatically.

Basic option analytics, including Black-Scholes pricing, implied volatility, and Greeks, will provide an initial analytical layer on top of the market data. More advanced functionality can then be developed after this core infrastructure is reliable.

## Proposed Tech Stack
<ul>
    <li>Python</li>
    <li>FastAPI</li>
    <li>React + TypeScript</li>
    <li>Synthethic Market Data in Python</li>
    <li>PostgreSQL</li>
</ul>

## Project Members
<ul>
    <li>Alexander Dominguez Zhakav</li>
    <li>Alexander K'Meyer</li>
    <li>Suhrobjon</li>
</ul>