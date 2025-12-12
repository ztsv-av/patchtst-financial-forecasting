import pandas as pd

from io import BytesIO

from developer.parser import parse_datatype


def parse_core_stock(
        data,
        functiondict:dict,
        datatype:str="json",
        return_metadata:bool=False
):
    """
    Parses stock data from Alpha Vantage Stock API into readable-by-human format.

    Args:
        data
            Return object from a stock API caller function in alphavantage.py.
        
        function:dict
            Dictionary corresponding to an API caller function taken from
            function.py.

        datatype:str='json'
            Strings 'json' and 'csv' are accepted with the following
            specifications: 'json' returns the daily time series in JSON format;
            'csv' returns the time series as a CSV (comma separated value) file.

        return_metadata:bool=False
            If True, returns metadata of the called object alongside the parsed
            dataset.
            
            Only applicable for datatype='json'.
    """
    parse_datatype(datatype=datatype)

    if datatype == 'json':
        dataset = pd.DataFrame.from_dict(
            data=data[
                list(data.keys())[1]
            ],
            orient="index",
        )
        dataset.columns = functiondict['ohlcv']
        dataset.index.name = 'Timestamp'
        dataset = dataset.astype(float)
        
        if return_metadata:
            metadata = pd.DataFrame(
                data=[
                    data[list(data.keys())[0]].values()
                ],
                columns=functiondict['metadata'],
            )

            return dataset, metadata
        else:
            return dataset
    
    else:
        dataset = pd.read_csv(
            delimiter=",",
            filepath_or_buffer=BytesIO(data.content),
            index_col=0
        )
        dataset.columns = functiondict['ohlcv']
        dataset.index.name = 'Timestamp'

        return dataset


def parse_news(
    data
):
    """
    Parses news data from Alpha Vantage Stock API into readable-by-human format.

    Args:
        data
            Return object from a news API caller function in alphavantage.py
    """
    pass


def parse_indicator(
        data,
        functiondict:dict,
        datatype:str="json",
        return_metadata:bool=False
):
    """
    Parses indicator data from Alpha Vantage Stock API into readable-by-human
    format.

    Args:
        data
            Return object from a technical indicator API caller function in
            alphavantage.py

            For example, bbands(...) or macdext(...).

        function:dict
            Dictionary corresponding to an API caller function taken from
            function.py.

        datatype:str='json'
            Strings 'json' and 'csv' are accepted with the following
            specifications: 'json' returns the daily time series in JSON format;
            'csv' returns the time series as a CSV (comma separated value) file.

        return_metadata:bool=False
            If True, returns metadata of the called object alongside the parsed
            dataset.
            
            Only applicable for datatype='json'.
    """
    if datatype == 'json':
        dataset = pd.DataFrame.from_dict(
            data=data[
                list(data.keys())[1]
            ],
            orient="index",
        )
        dataset.columns = functiondict['columns']
        dataset.index.name = 'Timestamp'
        dataset = dataset.astype(float)
        
        if return_metadata:
            metadata = pd.DataFrame(
                data=[
                    data[list(data.keys())[0]].values()
                ],
                columns=functiondict['metadata'],
            )

            return dataset, metadata
        else:
            return dataset
    
    else:
        dataset = pd.read_csv(
            delimiter=",",
            filepath_or_buffer=BytesIO(data.content),
            index_col=0
        )
        dataset.columns = functiondict['columns']
        dataset.index.name = 'Timestamp'

        return dataset