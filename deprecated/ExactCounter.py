from pyspark.sql import SparkSession
import DM8106_T9_Frequent_Item_Detection.deprecated.ConvertToCompatible as ConvertToCompatible

def set_up():

    spark = SparkSession.builder \
    .master("local[*]") \
    .appName("Test") \
    .getOrCreate()

    df = spark.read.parquet(str(ConvertToCompatible.converter()))

    return df

def exact_counter(df):

    counter_dict ={}

    column = "Opening"
    for row in df.select(column).toLocalIterator():
        item = row[column]
        if item in counter_dict:
            counter_dict[item] +=1
        else:
            counter_dict[item] = 1


    return counter_dict   

def main():
    
    counter_dict = exact_counter(set_up())

    frequent_item = max(counter_dict, key=counter_dict.get)

    print(frequent_item)


main()

