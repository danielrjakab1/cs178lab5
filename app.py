from flask import Flask, render_template, request
import duckdb

app = Flask(__name__)
continuous_columns = ['humidity', 'temp', 'wind']
discrete_columns = ['day']
months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
days = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
sorted_months = sorted(months)

@app.route('/')
def index():
    scatter_ranges_query = "SELECT MIN(X), MAX(X), MIN(Y), MAX(Y) FROM forestfires.csv" # Retrieves the minimum and maximum X and Y coordinates
    scatter_ranges_results = duckdb.sql(scatter_ranges_query).df()
    scatter_ranges = [scatter_ranges_results.iloc[0, 0], scatter_ranges_results.iloc[0, 1], scatter_ranges_results.iloc[0, 2], scatter_ranges_results.iloc[0, 3]] # TODO --> DONE: Define a list [minimum of X, maximum of X, minimum of Y, maximum of Y]
    
    max_count_query = "SELECT MAX(month_count) FROM (SELECT COUNT(*) AS month_count FROM forestfires.csv GROUP BY month)"
    max_count_results = duckdb.sql(max_count_query).df()
    max_count = int(max_count_results.iloc[0, 0])

    filter_ranges_query = "SELECT MIN(humidity), MAX(humidity), MIN(temp), MAX(temp), MIN(wind), MAX(wind) FROM forestfires.csv" # TODO --> DONE: write a query that retrieves the the minimum and maximum value for each slider
    filter_ranges_results = duckdb.sql(filter_ranges_query).df()
    filter_ranges = {"humidity": [filter_ranges_results.iloc[0,0], filter_ranges_results.iloc[0,1]],
                     "temp": [filter_ranges_results.iloc[0,2], filter_ranges_results.iloc[0,3]],
                     "wind": [filter_ranges_results.iloc[0,4], filter_ranges_results.iloc[0,5]]}  #TODO -->DONE: Create a dictionary where each key is a filter and values are the minimum and maximum values


    return render_template(
        'index.html', months=months, days=days,
        filter_ranges=filter_ranges, scatter_ranges=scatter_ranges, max_count=max_count
    )

@app.route('/update', methods=["POST"])
def update():
    request_data = request.get_json()
    continuous_predicate = ' AND '.join([f'({column} >= {request_data[column][0]} AND {column} <= {request_data[column][1]})' for column in continuous_columns]) # TODO --> DONE: update where clause from sliders
    discrete_predicate = ' AND '.join([f"{column} IN ({', '.join([repr(d) for d in request_data[column]])})" for column in discrete_columns]) # TODO --> DONE: update where clause from checkboxes
    predicate = ' AND '.join([continuous_predicate, discrete_predicate]) # Combine where clause from sliders and checkboxes

    scatter_query = f'SELECT X, Y FROM forestfires.csv WHERE {predicate}'
    scatter_results = duckdb.sql(scatter_query).df()
    # The dict keys weren't matchin what d3 code expected so I renamed the columns
    scatter_data = scatter_results.rename(columns={'X': 'x', 'Y': 'y'}).to_dict('records') # TODO-->DONE: Extract the data that will populate the scatter plot

    bar_query = f'''
        SELECT month, COUNT(*) AS count
        FROM forestfires.csv
        WHERE {predicate}
        GROUP BY month
    ''' # TODO:  DONE Write a query that retrieves the number of forest fires per month after filtering
    bar_results = duckdb.sql(bar_query).df()
    bar_results['month'] = bar_results.index.map({i: sorted_months[i] for i in range(len(sorted_months))})
    bar_data = bar_results.to_dict('records') 
    # TODO: DONEExtract the data that will populate the bar chart from the results
    max_count = int(bar_results['count'].max()) if not bar_results.empty else 0 
    # TODO: DONE Extract the maximum number of forest fires in a single month from the results

    return {'scatter_data': scatter_data, 'bar_data': bar_data, 'max_count': max_count}

if __name__ == "__main__":
    app.run(debug=True)
    