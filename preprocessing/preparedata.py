import os

import numpy as np
import pandas as pd

from developer.config import *
from developer.parser import *

def verify_timestamps(
        tickers:list
):
    """
    Checks ticker timestamps and asserts whether they are equal by removing
    duplicates column-wise.

    Args:
        tickers:list
            List of stock tickers in folder data/, elements must be names of
            .csv files.
    """
    dataset = pd.DataFrame(
        columns=tickers
    )

    for ticker in tickers:
        dataset[ticker] = pd.read_csv(
            filepath_or_buffer=f"data/{ticker}.csv"
        )["Timestamp"]

    if len(
        dataset.T.drop_duplicates(inplace=True, keep=False)
    ) == 0:
        print("Timestamps match")
    else:
        print(f"Timestamps are different, please analyze further")

        return dataset


def merge_data(
        symbol:str,
        date_from:str="",
        include_balancesheet:bool=True,
        include_bbands:bool=True,
        include_cashflow:bool=True,
        include_earnings:bool=True,
        include_income:bool=True,
        include_macdext:bool=True,
        include_rsi:bool=True,
        include_volume:bool=True,
        ohlc:str="High",
        padding:bool=False,
):
    """
    Data preparation function that consolidates price, volume and statement
    stock history in pd.DataFrame.

    Args:
        symbol:str
            The name of the equity of your choice. For example: symbol=IBM

        include_balancesheet:bool=True
            If True, balance sheet statements will be included.

            Columns fiscalDateEnding and reportedCurrency are dropped.

        include_bbands:bool=True
            If True, BBANDS indicator will be included.

        include_cashflow:bool=True
            If True, cashflow statements will be included.

            Columns fiscalDateEnding and reportedCurrency are dropped.

        include_earnings:bool=True
            if True, earnings statements will be included.

            Columns fiscalDateEnding and reportedDate are dropped.

        include_income:bool=True
            If True, income statements will be included.

            Columns fiscalDateEnding, reportedDate, surprise and
            surprisePercentage are dropped.

        include macdext:bool=True
            If True, MACDEXT indicator will be included.

        include_rsi:bool=True
            If True, RSI indicator will be included.

        include_volume:bool=True
            If True, traded volume figures will be included.

        ohlc:str="High"
            Which price column in .csv to consider.

        padding:bool=False
            Resulting dataset is back-filled automatically when returned, hence
            data can only be empty at the tail.

            If True, empty values are filled with zeros.

        date_from:str=all
            If not empty, keep entries with timestamp (index) not older than
            "date_from".

            Must be in format "YYYY-MM-DD".

            For example, date_from="2020-12-31".
    """
    parse_ohlc(ohlc)

    source = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}.csv",
        index_col=0
    )
    source.index = pd.to_datetime(source.index)

    if len(date_from) != 0:
        source = merge_date_from(
            source=source,
            date_from=date_from
        )

    dataset = pd.DataFrame(
        index = source.index
    )

    dataset = dataset.merge(
        source[ohlc],
        how="inner", left_index=True, right_index=True
    )

    if include_volume:
        dataset = dataset.merge(
            source["Volume"],
            how="left", left_index=True, right_index=True
        )

    if include_balancesheet:
        dataset = merge_balancesheet(
            dataset=dataset,
            symbol=symbol
        )

    if include_cashflow:
        dataset = merge_cashflow(
            dataset=dataset,
            symbol=symbol
        )

    if include_income:
        dataset = merge_income(
            dataset=dataset,
            symbol=symbol
        )

    if include_earnings:
        dataset = merge_earnings(
            dataset=dataset,
            symbol=symbol
        )

    if include_bbands:
        dataset = merge_bbands(
            dataset=dataset,
            symbol=symbol
        )
            
    if include_macdext:
        dataset = merge_macdext(
            dataset=dataset,
            symbol=symbol
        )
    
    if include_rsi:
        dataset = merge_rsi(
            dataset=dataset,
            symbol=symbol
        )

    dataset = dataset.applymap(lambda x: None if x == "None" else x)
    dataset = dataset.astype(float).bfill()
    
    if padding:
        dataset.fillna(0, inplace=True)
    
    return dataset


def merge_date_from(source:pd.DataFrame, date_from:str):
    """
    Returns dataset with entries not older than 'date_from'.

    Args:
        source:pd.DataFrame
            Dataframe with prices loaded from data/ folder. 

        date_from:str
            From which date (index) the source is trimmed.
            
            Must be in format "YYYY-MM-DD".

            For example, date_from="2020-12-31".
    """
    parse_date_from(date_from)

    horizonmask = source.index >= pd.Timestamp(
        year=int(date_from.split("-")[0]),
        month=int(date_from.split("-")[1]),
        day=int(date_from.split("-")[2])
    )
    
    return source.loc[horizonmask]


def merge_balancesheet(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with balance sheet statement.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    statement = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-balancesheet.csv",
        index_col=0).drop(labels=BALANCE_SHEET["columns_to_drop"],
        axis=1,
    )
    statement.index = pd.to_datetime(statement.index)

    for fiscal in statement.index:
        horizon = horizon_fiscal(
            year=fiscal.year,
            month=fiscal.month,
            day=fiscal.day
        )
        horizonmask = (dataset.index >= horizon[0]) & (dataset.index <= horizon[1])

        dataset.loc[
            horizonmask,
            statement.columns
        ] = statement.loc[fiscal].values

    return dataset


def merge_cashflow(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with cashflow statement.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    statement = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-cashflow.csv",
        index_col=0).drop(labels=CASH_FLOW["columns_to_drop"],
        axis=1,
    )
    statement.index = pd.to_datetime(statement.index)
    dataset[statement.columns] = None

    for fiscal in statement.index:
        horizon = horizon_fiscal(
            year=fiscal.year,
            month=fiscal.month,
            day=fiscal.day
        )
        horizonmask = (dataset.index >= horizon[0]) & (dataset.index <= horizon[1])
        dataset.loc[
            horizonmask,
            statement.columns
        ] = statement.loc[fiscal].values

    return dataset


def merge_income(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with income statement.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    statement = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-incomestatement.csv",
        index_col=0).drop(labels=INCOME_STATEMENT["columns_to_drop"],
        axis=1,
    )
    statement.index = pd.to_datetime(statement.index)
    dataset[statement.columns] = None

    for fiscal in statement.index:
        horizon = horizon_fiscal(
            year=fiscal.year,
            month=fiscal.month,
            day=fiscal.day
        )
        horizonmask = (dataset.index >= horizon[0]) & (dataset.index <= horizon[1])
        dataset.loc[
            horizonmask,
            statement.columns
        ] = statement.loc[fiscal].values

    return dataset


def merge_earnings(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with earnings statement.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    statement = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-earnings.csv",
        index_col=1).drop(labels=EARNINGS["columns_to_drop"],
        axis=1,
    )
    statement.index = pd.to_datetime(statement.index)
    dataset[statement.columns] = None

    for date in statement.index:
        horizon = horizon_reported(
            year=date.year,
            month=date.month,
            day=date.day
        )
        horizonmask = (dataset.index >= horizon[0]) & (dataset.index <= horizon[1])
        dataset.loc[
            horizonmask,
            statement.columns
        ] = statement.loc[date].values

    return dataset


def merge_bbands(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with BBANDS indicator.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    indicator = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-bbands.csv",
        index_col=0
    )
    indicator.index =pd.to_datetime(indicator.index)

    dataset = dataset.merge(
        indicator[BBANDS["columns"]],
        how="left", left_index=True, right_index=True
    )

    return dataset


def merge_macdext(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with MACDEXT indicator.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    indicator = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-macdext.csv",
        index_col=0
    )
    indicator.index = pd.to_datetime(indicator.index)

    dataset = dataset.merge(
        indicator[MACDEXT["columns"]],
        how="left", left_index=True, right_index=True
    )

    return dataset


def merge_rsi(dataset:pd.DataFrame, symbol:str):
    """
    Merges dataset object with RSI indicator.

    Args:
        dataset:pd.DataFrame
            Dataframe with prices/volumes loaded from data/ folder. 

        symbol:str
            The name of the equity of your choice. For example: symbol=IBM
    """
    indicator = pd.read_csv(
        filepath_or_buffer=f"data/{symbol}-rsi.csv",
        index_col=0
    )
    indicator.index =pd.to_datetime(indicator.index)

    dataset = dataset.merge(
        indicator[RSI["columns"]],
        how="left", left_index=True, right_index=True
    )

    return dataset


def horizon_fiscal(year:int, month:int, day:int):
    """
    Data helper function that returns a date range starting from it and ending
    with a last date of its quarter.

    This function is used during mapping of quarterly fiscal statements to
    working-days stock values.

    Args:
        year:int
            Year of the reference date.

        month:int
            Month of the reference date.

        day:int
            Day of the reference date.
    """
    CALENDAR = {
        "Q1": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year + 1, month=3, day=31),
        ],
        "Q2": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=6, day=30),
        ],
        "Q3": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=9, day=30),
        ],
        "Q4": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=12, day=31),
        ],
    }

    if month in [1, 2, 3]:
        return CALENDAR["Q2"]
    elif month in [4, 5, 6]:
        return CALENDAR["Q3"]
    elif month in [7, 8, 9]:
        return CALENDAR["Q4"]
    else:
        return CALENDAR["Q1"]


def horizon_reported(year:int, month:int, day:int):
    """
    Data helper function that returns a date range starting from it and ending
    with a last date of its quarter.

    This function is used during mapping of quarterly reported statements to
    working-days stock values.

    Consider the following reported dates: 2023-11-01 and 2024-03-05.
    
    This function will generate two horizons: [2023-11-01, 2023-12-31] and
    [2024-03-05, 2024-03-31].
    
    There is a gap between 2024-01-01 and 2024-03-04, which should be
    backward-filled, f.e., with pd.DataFrame.bfill() function.

    Args:
        year:int
            Year of the reference date.

        month:int
            Month of the reference date.

        day:int
            Day of the reference date.
    """
    CALENDAR = {
        "Q1": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=3, day=31),
        ],
        "Q2": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=6, day=30),
        ],
        "Q3": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=9, day=30),
        ],
        "Q4": [
            pd.Timestamp(year=year, month=month, day=day),
            pd.Timestamp(year=year, month=12, day=31),
        ]
    }

    if month in [12, 1, 2, 3]:
        return CALENDAR["Q1"]
    elif month in [4, 5, 6]:
        return CALENDAR["Q2"]
    elif month in [7, 8, 9]:
        return CALENDAR["Q3"]
    else:
        return CALENDAR["Q4"]
    

def consolidate_data(
        tickers:list,
        columns:list=[],
        remove_nan:bool=True
):
    """
    Data preparation function that loads merged dataset per ticker in 'tickers'
    and consolidates them based on the intersection of columns.

    Args:
        columns:list
            Columns by which datasets per each ticker are consolidated.

            If empty, data helper function find_column_intersection() is run.

        tickers:list
            List of stock tickers in folder data/, elements must be names of
            .csv files.

        remove_nan:bool=True
            Data is already back-filled by merge_data() function, hence data can
            only be empty at the tail.

            If True, completely empty rows in the tail are removed.
    """
    if len(columns) == 0:
        columns = find_column_intersection(
            tickers=tickers,
            export_intersection=False
        )

    for ticker in tickers:
        pass


def find_column_intersection(
    tickers:list,
    export_intersection:bool=True
):
    """
    Data helper function that loads merged datasets for all 'tickers' and finds
    intersection of columns.

    Args:
        tickers:list
            List of stock tickers in folder data/, elements must be names of
            .csv files.

        export_intersection:bool=True
            If True, the list is saved as .csv, otherwise returned.
    """
    COLUMNS = {}
    for ticker in tickers:
        COLUMNS[ticker] = pd.read_csv(
            filepath_or_buffer=f"data/{ticker}-merged.csv",
            index_col=0
        ).columns.values

    intersection = set(COLUMNS[next(iter(COLUMNS))])
    for column in COLUMNS.values():
        intersection = intersection.intersection(column)

    if export_intersection:
        pd.DataFrame(
            columns=list(intersection)
        ).to_csv("data/column-intersection.csv", index=False)
    else:
        return list(intersection)
    

def common_first_timestamp(tickers:list):
    """
    Data helper function that loads merged datasets for all 'tickers' and finds
    the first index (earliest timestamp) of a row without nulls present in all
    datasets.

    Args:
        tickers:list
            List of stock tickers in folder data/, elements must be names of
            .csv files.
    """
    indices = []

    for ticker in tickers:
        dataset = pd.read_csv(
            filepath_or_buffer=f"data/{ticker}-merged.csv",
            index_col=0
        )
        index = datetime.strptime(
            dataset[dataset.notnull().all(axis=1)].index[-1], "%Y-%m-%d"
        )
        print(index,ticker)
        indices.append(index)
        
    return str(max(indices)).split(" ")[0]
        