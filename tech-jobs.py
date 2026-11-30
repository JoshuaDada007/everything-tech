from faulthandler import is_enabled

from selenium import webdriver
from selenium.common import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import random

import json
import boto3

from botocore.exceptions import ClientError
from decimal import Decimal
from boto3.dynamodb.conditions import Key



chrome_options = Options()

chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-notifications")

driver = webdriver.Chrome(options=chrome_options)

dynamodb = boto3.resource('dynamodb', region_name='us-east-2')

dynamodb_table = dynamodb.Table('tech-jobs')
count = 1

status_check_path = '/status'
employee_path = '/employee'
employees_path = '/employees'



def build_response(status_code, body):

    return {

        'statusCode': status_code,

        'headers': {
            'Content-Type': 'application/json'
        },

        'body': json.dumps(body, cls=DecimalEncoder)
    }

def get_employee(job_id):

    try:

        # Retrieve employee using partition key
        response = dynamodb_table.get_item(
            Key={'job_id': job_id}
        )

        return build_response(200, response.get('Item'))

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# GET ALL EMPLOYEES
# ==========================================

def get_employees():

    try:

        # Initialize scan parameters
        # scan_params = {}

        return build_response(
            200,
            scan_dynamo_records()
        )

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# SCAN DYNAMODB RECORDS
# ==========================================

def scan_dynamo_records():
    employees = []
    scan_params = {}

    while True:
        response = dynamodb_table.scan(**scan_params)

        employees.extend(response.get('Items', []))

        if 'LastEvaluatedKey' not in response:
            break

        scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']

    return {'employees': employees}

# ==========================================
# CREATE EMPLOYEE
# ==========================================

def save_employee(request_body):

    try:

        # Insert employee into DynamoDB
        dynamodb_table.put_item(Item=request_body)

        body = {
            'Operation': 'SAVE',
            'Message': 'SUCCESS',
            'Item': request_body
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# UPDATE EMPLOYEE - ONE ATTRIBUTE AT A TIME
# ==========================================

def modify_employee(job_id, update_key, update_value):

    try:

        # Update one employee attribute
        response = dynamodb_table.update_item(

            # Identify employee using partition key
            Key={'job_id': job_id},

            # Specify the attribute to update
            UpdateExpression='SET #attribute = :value',

            # Map placeholder to actual attribute name
            ExpressionAttributeNames={
                '#attribute': update_key
            },

            # Provide the new attribute value
            ExpressionAttributeValues={
                ':value': update_value
            },

            # Return updated attributes
            ReturnValues='UPDATED_NEW'
        )

        body = {
            'Operation': 'UPDATE',
            'Message': 'SUCCESS',
            'UpdatedAttributes': response.get('Attributes', {})
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# DELETE EMPLOYEE
# ==========================================

def delete_employee(job_id):

    try:

        response = dynamodb_table.delete_item(

            # Identify employee using partition key
            Key={'job_id': job_id},

            # Return previous employee information
            ReturnValues='ALL_OLD'
        )

        body = {
            'Operation': 'DELETE',
            'Message': 'SUCCESS',
            'Item': response.get('Attributes', {})
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# DECIMAL ENCODER
# ==========================================

class DecimalEncoder(json.JSONEncoder):

    def default(self, obj):

        if isinstance(obj, Decimal):

            # Check if Decimal is a whole number
            if obj % 1 == 0:

                return int(obj)

            else:

                return float(obj)

        # Let the base class handle other objects
        return super(DecimalEncoder, self).default(obj)



def lambda_handler(event, context):

    # Print incoming request to CloudWatch Logs
    print('Request event:', event)

    response = None

    try:

        # Extract HTTP method and path
        http_method = event.get('httpMethod')
        path = event.get('path')

        # GET /status
        if http_method == 'GET' and path == status_check_path:

            response = build_response(200, 'Service is operational')

        # GET /employee?employeeid=123
        elif http_method == 'GET' and path == employee_path:

            job_id = event['queryStringParameters']['job_id']

            response = get_employee(job_id)

        # GET /employees
        elif http_method == 'GET' and path == employees_path:

            response = get_employees()

        # POST /employee
        elif http_method == 'POST' and path == employee_path:

            response = save_employee(json.loads(event['body']))

        # PATCH /employee
        elif http_method == 'PATCH' and path == employee_path:

            body = json.loads(event['body'])

            response = modify_employee(
                body['job_id'],
                body['updateKey'],
                body['updateValue']
            )

        # DELETE /employee
        elif http_method == 'DELETE' and path == employee_path:

            body = json.loads(event['body'])

            response = delete_employee(body['job_id'])

        # Unknown method or path
        else:

            response = build_response(404, '404 Not Found')

    except Exception as e:

        print('Error:', e)

        response = build_response(400, 'Error processing request')

    return response


event = {
                'httpMethod': 'GET',
                
                'path': '/employees'
            }
response = lambda_handler(event, None)




            

#########################
# INTERNSHIP SCRAPER
#########################
try:
    driver.get("https://github.com/aprameyak/2027-tech-jobs/blob/main/SUMMER.md")
    

    print("Chrome launched successfully!")
    print("Page title:", driver.title)
    listings = []
    posting = None
    try:        
        
        WebDriverWait(driver, 100).until(EC.presence_of_all_elements_located((By.TAG_NAME, "table")))
        table = driver.find_element(By.TAG_NAME, "table")
        t_body = table.find_element(By.TAG_NAME, "tbody")
        rows = t_body.find_elements(By.TAG_NAME, 'tr')
        print("This is the length of rows")
        print("#####################")
        print(len(rows))
        
        
        # print("#####################")
        # print("#####################")
        # print("This is the first 100 listings")       
        
        for row in rows:            
    
            data = row.find_elements(By.TAG_NAME, "td")
            link = data[4].find_element(By.TAG_NAME, 'a').get_attribute("href")
            posting = {'job_id': str(count),'job_type': 'Summer 2027 Internships','company':data[0].text, 'role': data[1].text, 'location' : data[2].text, 'education': data[3].text, 'url': link, 'date' : data[5].text}
            listings.append(posting)
            print(posting)
            count += 1
            
        for list in listings:
                            
            event = {
                'httpMethod': 'POST',
                'body': json.dumps(list),
                'path': '/employee'
            }

            response = lambda_handler(event, None)
            
            

        
    
    
    
    except NoSuchElementException as e:
        print(e)
              
            
        

finally:
    # driver.quit()
    pass

# ==========================================
# GET ONE EMPLOYEE
# ==========================================


# ==========================================
# BUILD API RESPONSE
# ==========================================

event = {
        'httpMethod': 'GET',
        'path': '/employees'
    }

response = lambda_handler(event, None)

for r in response:
    print(r)


# #######################
# CO-OP SCRAPER
# #######################
    
try:
    listings = []
    postings = None
    
    driver.get("https://github.com/aprameyak/2027-tech-jobs/blob/main/OFFCYCLE.md")
    WebDriverWait(driver, 100).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'table')))
    element = driver.find_element(By.TAG_NAME, "table")
    body = driver.find_element(By.TAG_NAME, 'tbody')
    rows = body.find_elements(By.TAG_NAME, 'tr')
    print("This is the length of job roles")
    print(len(rows))
    
    for row in rows:
        data = row.find_elements(By.TAG_NAME, "td")
        
        link = data[5].find_element(By.TAG_NAME, 'a').get_attribute("href")

        postings = {'job_id': str(count), 'job_type':'Internships / Co-ops', 'company': data[0].text, 'role': data[1].text, 'location': data[2].text, 'season': data[3].text, 'education': data[4].text,'date': data[6].text, 'url': link }
        listings.append(postings)
        count += 1
        print(postings)
        
    for list in listings:
                            
        event = {
            'httpMethod': 'POST',
            'body': json.dumps(list),
            'path': '/employee'
        }

        response = lambda_handler(event, None)
                
        
    
    
except NoSuchElementException as e:
    print(e)

finally:
    pass
    # driver.quit()
    
    
    
    
    
#######################
# New Grad SCRAPER
#######################

try:
    listings = []
    postings = None
    driver.get("https://github.com/aprameyak/2027-tech-jobs/blob/main/NEWGRAD.md")
    WebDriverWait(driver, 100).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'table')))
    element = driver.find_element(By.TAG_NAME, "table")
    body = driver.find_element(By.TAG_NAME, 'tbody')
    rows = body.find_elements(By.TAG_NAME, 'tr')
    print("This is the length of job roles")
    print(len(rows))
    
    for row in rows:
        
        data = row.find_elements(By.TAG_NAME, "td")
        
        link = data[5].find_element(By.TAG_NAME, 'a').get_attribute("href")

        postings = {'job_id': str(count), 'job_type':'New Grad', 'company': data[0].text, 'role': data[1].text, 'location': data[2].text, 'season': data[3].text, 'education': data[4].text,'date': data[6].text, 'url': link }
        listings.append(postings)
        count += 1
        print(postings)
        
    for list in listings:
                                
        event = {
            'httpMethod': 'POST',
            'body': json.dumps(list),
            'path': '/employee'
        }

        response = lambda_handler(event, None)
        
except NoSuchElementException as e:
    print(e)

    


