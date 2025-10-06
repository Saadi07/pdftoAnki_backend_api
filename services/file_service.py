import json
from json import JSONDecodeError
from fastapi import File
import openai
import os
import time
import base64
import html
from typing import Union
import genanki
from fastapi.responses import JSONResponse
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, Spacer, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import time
from fastapi import UploadFile
from tenacity import (
    retry,
    stop_after_attempt,
    retry_if_exception_type,
    wait_random_exponential,
    wait_exponential
)
from bson import ObjectId
from services.users_service import configure_user_limit, check_user_word_count_limit
from utilities.utils import update_file_upload_status
from database.db import db
from config.configuration import OPEN_AI_API_KEY, MODEL_VARIATION, OPEN_AI_API_BASE, OPEN_AI_API_TYPE, OPEN_AI_API_VERSION, HELICONE_API_KEY, BLOB_CONFIG
from config.logger import logger
import fitz
from utilities.utils import upload_original_pdf , upload_flashcard_files , del_flashcard_files
from config.prompts import get_anki_generation_prompt, get_mcqs_generation_prompt_v2 ,get_cloze_generation_prompt, get_legacy_anki_generation_prompt

allowedExtensions = ['.pdf']


def extract_text_as_pages_from_pdf(file: File, deck_id):
    try:
        pages = []
        doc = fitz.open(stream=file, filetype="pdf")
        for page in doc:
            page_text = page.get_text()
            pages.append(page_text)
        return pages
    except Exception as e:
        update_file_upload_status(deck_id, status='failed', progress=100)
        logger.error(f"Error extracting text from pdf : {e}")
        return JSONResponse(
            status_code=500,
            content={"message": e}
        )

def calculate_word_count(text, deck_id):
    try:
        return len(text.split())
    except Exception as e:
        update_file_upload_status(deck_id, status='failed', progress=100)
        logger.error(f"Error while calculatin word count : {e}")
        return JSONResponse(
            status_code=500,
            content={"message": f"Error while calculating word count : {e}"}
        )


def split_text_into_chunks(pages, deck_id):
    try:
        chunks = []
        for page in pages:
            page_length = calculate_word_count(page, deck_id)
            if page_length < 1050:
                chunks.append(page)
            else:
                page_paras = page.split('\n')
                for para in page_paras:
                    chunks.append(para)
        return chunks
    except Exception as e:
        update_file_upload_status(deck_id, status='failed', progress=100)
        logger.error(f"Error while splitting into chunks : {e}")
        return JSONResponse(
            status_code=500,
            content={"message": f"Error while splitting text into chunks : {e}"}
        )

@retry(retry=retry_if_exception_type(JSONDecodeError),wait=wait_exponential(multiplier=2, min=15,max=240), stop=stop_after_attempt(3))
def completion_and_parsing_with_backoff(**kwargs):
    api_resp = openai.ChatCompletion.create(**kwargs)
    # print(f"GPT Raw response : {api_resp}")
    try:
        res = json.loads(api_resp['choices'][0]['message']['content'])
        return res
    except:
        return {}
    
def delete_deck(deck_id: str):
    try:
        db["decks"].delete_one({"_id": ObjectId(deck_id)})

        return JSONResponse(
            content={"message": f"Deck with ID {deck_id} has been deleted"}
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"message": f"An error occurred: {str(e)}"}
        )
    
def update_user_deck(user_info: dict, flashcards: list,original_pdf_file_url:str, deck_id: str, flashcards_pdf_url: object, anki_file_url: object, text_file_url: object):
    try:
        existing_deck = db["decks"].find_one({"_id": ObjectId(deck_id)})

        if not existing_deck:
            return False
        
        db["decks"].update_one(
            {"_id": ObjectId(deck_id)},
            {"$set": {
                    "flashcards": flashcards,
                    "original_pdf_file_url": original_pdf_file_url,
                    "flashcards_pdf_url": flashcards_pdf_url,
                    "anki_file_url": anki_file_url,
                    "text_file_url": text_file_url,
                    "total_flash_cards": len(flashcards),
                    "status":"completed",
                    "email":user_info['email']
                }}
        )

        return True
    # Leaving comment to look into this later on, there is bug it is not returning json in case of exception 
    except Exception as e:
        logger.error("Error occured while updating deck")
        return False

def generate_flashcards_via_prompt(deck_type:str,all_chunks:list,user_info:dict,model_choice:str,temperature:float,helicone_key:str, language:str, deck_id:str, question_amount:str = "StandardQuestions"):
    flashcardsArray = []
    total_chunks = len(all_chunks)
    progress = 30
    for chunk in all_chunks:
            if(len(chunk)< 40):
                continue
            progress += 60 / total_chunks
            if progress > 90:
                progress = 90

            update_file_upload_status(deck_id, status='in-progress', progress=progress)

            if(deck_type=="anki"):
                generation_prompt =  get_anki_generation_prompt(language, chunk)
                if question_amount == "LegacyQuestions":
                    generation_prompt = get_legacy_anki_generation_prompt(language, chunk)  # This function needs to be defined
                else:
                    generation_prompt = get_anki_generation_prompt(language, chunk)
            elif(deck_type=='mcq'):
                generation_prompt =  get_mcqs_generation_prompt_v2(language, chunk)
            elif(deck_type=='cloze'): # now implement cloze functionality
                generation_prompt = get_cloze_generation_prompt(language, chunk)
     
            try:
                generated_content =  completion_and_parsing_with_backoff(
                    engine=model_choice,
                    messages=generation_prompt,
                    temperature=temperature,
                    max_tokens=2000,
                    top_p=0.95,
                    frequency_penalty=0,
                    presence_penalty=0,
                    stop=None,
                    headers={
                        "Helicone-Auth": "Bearer "+ helicone_key,
                        "Helicone-OpenAI-Api-Base": "https://pdf2anki.openai.azure.com",
                    }
                )
                if('choices' in generated_content and generated_content['choices'] and 'finish_reason' in generated_content['choices'] and generated_content['choices'][0]['finish_reason'] == "content_filter"):
                    continue
                else:
                    # logger.info(2)
                    if(deck_type == "anki"):
                        for question in generated_content.keys():
                            flashcardsArray.append((question, generated_content[question]))

                    elif(deck_type=='mcq'):

                        for mcq_object in generated_content['mcqs']:

                            question = ''
                            choices = ''
                            correctOption = ''
                            explanation = ''

                            final_question = ''
                            final_answer = ''

                            for key in mcq_object.keys():
                                if(key=='question'):
                                    question = mcq_object[key]
                                elif(key=='choices'):
                                    choices = mcq_object[key]
                                elif(key=='correctOption'):
                                    correctOption  = mcq_object[key]
                                elif(key=='explanation'):
                                    explanation = mcq_object[key]
                        
                            final_question = question +"\n"+choices
                            final_answer = correctOption +"\n"+explanation

                            flashcardsArray.append((final_question,final_answer))\
                        
                    else:
                        # for cloze
                        if(isinstance(generated_content['cloze'],list)):
                            for cloze_statement in generated_content['cloze']:
                                cloze_statement = cloze_statement.replace("c2","c1")
                                cloze_statement = cloze_statement.replace("c3","c1")
                                cloze_statement = cloze_statement.replace("c4","c1")
                                cloze_statement = cloze_statement.replace("c5","c1")
                                flashcardsArray.append(cloze_statement)
                        else:
                            temp_cloze = generated_content['cloze']
                            temp_cloze = temp_cloze.replace("c2","c1")
                            temp_cloze = temp_cloze.replace("c3","c1")
                            temp_cloze = temp_cloze.replace("c4","c1")
                            temp_cloze = temp_cloze.replace("c5","c1")
                            flashcardsArray.append(generated_content['cloze'])

            except Exception as e:
                logger.error(f"Error in processing ankis: {e}")
                continue

    return flashcardsArray



def generate_anki_flashcards_with_openai(file: Union[UploadFile, None], temperature: float = 0.5, text_notes: str = "", deck_name: str = "sample_deck", user_info: dict = {}, deck_id: str= None , deck_type:str = "anki", language:str = "English", question_amount:str = "StandardQuestions"):
    try:
        if (file == None and text_notes == ""):
            delete_deck(deck_id)
            update_file_upload_status(deck_id, status='failed', progress=100)
            return JSONResponse(
                status_code=422,
                content={"message": "No file or text notes found"}
            )
        
        model_choice = MODEL_VARIATION
        openai.api_type = OPEN_AI_API_TYPE
        openai.api_base = OPEN_AI_API_BASE
        openai.api_version = OPEN_AI_API_VERSION
        openai.api_key = OPEN_AI_API_KEY
        helicone_key = HELICONE_API_KEY

        plan_details , flash_card_count , file_size_exceeded = configure_user_limit(user_info , file)

        if(file_size_exceeded):
            delete_deck(deck_id)
            update_file_upload_status(deck_id, status='failed', progress=100)
            return JSONResponse(
                    status_code=429,
                    content={"message": "Your PDF is beyond 200MB. Please upload a smaller one."}
                    )

        pages_text = []
        file_name = None
        file_url = None
        if (file != None):
            file_extension = os.path.splitext(file.filename)[1]
            if file_extension.lower() not in allowedExtensions:
                delete_deck(deck_id)
                update_file_upload_status(deck_id, status='failed', progress=100)
                return JSONResponse(
                status_code=429,
                content={"message": "Unsupported file uploaded. Please upload a PDF file."})
            file_name = file.filename

            file = file.file.read()
            
            try:
                file_url = upload_original_pdf(file,file_name,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['original_pdf_files_container_name'],user_info['email'])
            except Exception as e:
                return JSONResponse(
                status_code=500,
                content={"message": "Some error occured while saving file to cloud."})

            

            file_pages_text = extract_text_as_pages_from_pdf(file, deck_id)

            if(text_notes==""):
                pages_text.extend(file_pages_text)
            else:
                pages_text=[text_notes]
                pages_text.extend(file_pages_text)

        else:
            pages_text=[text_notes]


        flash_card_count+=1

        if(flash_card_count > plan_details['pdfs_limit_per_day']):
            delete_deck(deck_id)
            update_file_upload_status(deck_id, status='failed', progress=100)
            if (user_info['subscribed_plan'] == 'free'):
                return JSONResponse(
                status_code=429,
                content={"message": "You used up your 1/1 PDF quota. Please consider upgrading your plan to bypass this generation limit."})
            return JSONResponse(
                status_code=429,
                content={"message": "You have reached your 10/10 daily limit for flash card generation. Please try again tomorrow."})

        word_count_exceeded = check_user_word_count_limit(word_count= calculate_word_count(''.join(pages_text), deck_id) , word_count_limit=plan_details['word_count_limit'])
        
        if(word_count_exceeded):
            delete_deck(deck_id)
            update_file_upload_status(deck_id, status='failed', progress=100)
            return JSONResponse(
                status_code=429,
                content={"message": "Your PDF is beyond the 50,000 word limit. Kindly consider deleting some PDF pages."}
            )
        

        update_file_upload_status(deck_id, status='in-progress', progress=30)
        all_chunks = split_text_into_chunks(pages_text,deck_id)
        flashcardsArray = []
        flashcardsArray = generate_flashcards_via_prompt(deck_type,all_chunks,user_info,model_choice,temperature,helicone_key,language,deck_id, question_amount)
        if(len(flashcardsArray) == 0):
            delete_deck(deck_id)
            update_file_upload_status(deck_id, status='failed', progress=100)
            return JSONResponse(
                status_code=500,
                content={"message": "An error occurred while generating flashcards. Please try refreshing, pressing generate deck with AI again and re-generate again \nTo resolve this issue, please ensure the following:\n- Try to switch the browser (e.g Google Chrome) \n- Your VPN is turned off, as VPNs can interfere with the document processing.\n- The PDF is not encrypted; PDFAnki cannot process files that require a password to access their content.\n- The PDF file is not corrupted and can be opened in a standard PDF reader without any issues.\n- The text in the PDF is selectable and readable. If the document is a scan or an image, make sure it has been processed with Optical Character Recognition (OCR) to convert images of text into actual text.\n- If your PDF contains complex formatting or non-standard fonts, it may not be compatible with our system.\nIf you have gone through these steps and still encounter problems, please contact us at support@xon.so with your PDF file."}
            )

        update_file_upload_status(deck_id, status='in-progress', progress=90)

        flashcards_pdf_url = None

        if(deck_type=="anki"):
            try:
                flashcards_pdf_url = generate_pdf(flashcardsArray,user_info['email'],deck_name)
            except Exception as e:
                logger.error("Flash cards pdf generation error : ",e)

        elif(deck_type=="mcq"):
            try:   
                flashcards_pdf_url = generate_mcq_pdf(flashcardsArray,user_info['email'],deck_name)
            except Exception as e:
                logger.error("Flash cards mcq generation error : ",e)

        text_file_url = None
        try:
            if(deck_type=="anki" or deck_type=="mcq"):
                flash_card_text = generate_flash_cards_text(flashcardsArray)
                text_file_url = generate_text_file(flash_card_text,user_info['email'],deck_name)
        except Exception as e:
            logger.error("Flash cards text generation error : ",e)
        
        anki_file_url = None
        try:
            if(deck_type=="cloze"):
                anki_file_url = create_anki_cloze_deck(deck_name, flashcardsArray, user_info['email'])
            else:
                anki_file_url = create_anki_deck(deck_name, flashcardsArray, user_info['email'])
        except Exception as e:
            logger.error("Flash cards anki generation error : ",e)
        
        update_file_upload_status(deck_id, status='completed', progress=100)

        db["users"].update_one({'email': user_info['email']},{'$set': {'flash_card_count': flash_card_count}}, upsert=False)
        
        updated = update_user_deck(user_info, flashcardsArray, file_url, deck_id, flashcards_pdf_url, anki_file_url, text_file_url)
        if not updated:
            return JSONResponse(
                status_code=404,
                content={"message": f"Deck with ID '{deck_id}' not found for user '{user_info.get('email')}'."}
            )

        return {"original_pdf_file_url":file_url,"total_flash_cards":len(flashcardsArray),"flashcards":flashcardsArray,"flashcards_pdf_url":flashcards_pdf_url, "anki_file_url":anki_file_url , "text_file_url":text_file_url , "deck_name":deck_name , "number_of_generations":flash_card_count}

    except Exception as e:
        update_file_upload_status(deck_id, status='failed', progress=100)
        delete_deck(deck_id)
        logger.error(f"Error while generating flash cards : {e}")
        return JSONResponse(
            status_code=500,
            content={"message": f"Error while generating flash cards : {e}"}
        )

def generate_flash_cards_text(flash_card_array):
    flashcards_text = '\n'.join([f'{q}; {a}' for q, a in flash_card_array])
    return flashcards_text

def generate_text_file(flash_card_text,user_email,deck_name):

    current_timestamp = int(time.time())
    file_name = str(current_timestamp)+".txt"

    with open(file_name, 'w',encoding='utf-8') as f:
        f.write(flash_card_text)

    file_url = None
    with open(file_name, 'rb') as f:
        text_content = f.read()
        file_url = upload_flashcard_files(text_content,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['text_files_container_name'],user_email,deck_name,"text")
        

    os.remove(file_name)
    return file_url

def create_anki_deck(deckName,flashcards_array,user_email):

    current_timestamp = int(time.time())

    model = genanki.Model(
        1607392319,
        "PDF2Anki",
        fields=[
            {"name": "Question"},
            {"name": "Answer"},
            {"name": "Reference"},
        ],
        templates=[
            {
                "name": "Card 1",
                "qfmt": "<br>{{Question}}",
                "afmt": "<br>{{Question}}<hr id=answer>{{Answer}}",
            },
        ])

    # Create a new Anki deck
    deck = genanki.Deck(2059400110, deckName)

    # Loop over the flashcards
    for i, (question, answer) in enumerate(flashcards_array):
        try:
            question = str(question).encode("utf-8").decode('utf-8','ignore')
            answer = str(answer).encode("utf-8").decode('utf-8','ignore')
            question.replace("'","")
            answer.replace("'","")
            note = genanki.Note(model=model, fields=[question, answer, ""])
            deck.add_note(note)
        except Exception as e:
            logger.error("Error in flash card anki generation : ",e)
            pass

    # Generate the .apkg file
    apkg_filename = "./anki_files" + \
        f'{deckName}_{str(current_timestamp)}.apkg'

    if not os.path.exists("anki_files"):
        os.makedirs("anki_files")

    genanki.Package(deck).write_to_file(apkg_filename)

    file_url = None

    with open(apkg_filename, 'rb') as f:
        apkg_contents = f.read()
        file_url = upload_flashcard_files(apkg_contents,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['anki_files_container_name'],user_email,deckName,"anki")
    
    os.remove(apkg_filename)
    return file_url


def generate_mcq_pdf(mcq_array,user_email,deck_name):
    current_timestamp = int(time.time())
    file_path = "services/pdf_files/"+"mcq_"+str(current_timestamp)+".pdf"

    # Creating pdf_files if not exist
    if not os.path.exists("services/pdf_files"):
        os.makedirs("services/pdf_files")

    pdf = SimpleDocTemplate(file_path, pagesize=letter)
    styles = getSampleStyleSheet()

    # Create an empty list to collect the paragraphs (MCQs)
    elements = []

    for mcq_tuple in mcq_array:
        try:
            mcqs_content = mcq_tuple[0]+"\n"+mcq_tuple[1]
            lines = mcqs_content.split("\n")
            for line in lines:
                if line.strip() != "":  # Only add non-empty lines
                    try:
                        line = line.encode("utf-8").decode('utf-8','ignore')
                        line.replace("'","")
                        escaped_line = html.escape(line)
                        paragraph = Paragraph(escaped_line, styles['BodyText'])
                        elements.append(paragraph)
                        # Add a spacer for clearer separation
                        elements.append(Spacer(1, 6))
                    except:
                        pass

            # Add a spacer after each MCQ for even better separation
            elements.append(Spacer(1, 24))
        except Exception as e:
            logger.error("Error in flash card mcq generation : ",e)

    # Build the PDF
    pdf.build(elements)
    file_url = None
    with open(file_path, "rb") as file:
        file_content = file.read()
        file_url = upload_flashcard_files(file_content,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['flashcards_pdf_files_container_name'],user_email,deck_name,"flashcard_mcq_pdf")

    os.remove(file_path)
    return file_url

def generate_pdf(flashcards,user_email,deck_name):
    current_timestamp = int(time.time())
    file_path = "services/pdf_files/"+str(current_timestamp)+".pdf"

    # Creating pdf_files if not exist
    if not os.path.exists("services/pdf_files"):
        os.makedirs("services/pdf_files")

    pdf = SimpleDocTemplate(file_path, pagesize=letter)
    styles = getSampleStyleSheet()

    # Create a 2D list where each row represents a flashcard with two columns (Question and Answer)
    data = []
    for question, answer in flashcards:
        try:
            question = str(question).encode("utf-8").decode('utf-8','ignore')
            answer = str(answer).encode("utf-8").decode('utf-8','ignore')
            question.replace("'","")
            answer.replace("'","")
            escaped_question = html.escape(question)
            escaped_answer = html.escape(answer)
            question_paragraph = Paragraph(escaped_question, styles['BodyText'])
            answer_paragraph = Paragraph(escaped_answer, styles['BodyText'])
            data.append([question_paragraph, answer_paragraph])
        except Exception as e:
            logger.error("Error in flash card pdf : ",e)

    # Create a Table object and add the data to it with custom column widths and row heights
    table = Table(data, colWidths=[250, 250])

    # Style the table with grid and other decorations
    style = TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ])
    table.setStyle(style)

    # Build the PDF
    elements = [table]
    pdf.build(elements)
    file_url = None
    with open(file_path, "rb") as file:
        file_content = file.read()
        file_url = upload_flashcard_files(file_content,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['flashcards_pdf_files_container_name'],user_email,deck_name,"flashcard_pdf")

    os.remove(file_path)
    return file_url


def create_anki_cloze_deck(deckName, flashcards_array, user_email):
    current_timestamp = int(time.time())
    # print('Card array: ', flashcards_array)
    model = genanki.Model(
        1607392319,
        "ClozeModel",
        fields=[
            {"name": "Text"},
            {"name": "Extra"}
        ],
        templates=[
            {
                "name": "ClozeCard",
                "qfmt": "{{cloze:Text}}",  # Cloze deletion in question
                "afmt": "{{cloze:Text}}<br>{{Extra}}",  # Extra info in answer
            },
        ],
        model_type=genanki.Model.CLOZE  # Specify Cloze model type
    )
    
    deck = genanki.Deck(2059400110, deckName)

    for cloze_card in flashcards_array:
        try:
            # Each cloze_card should have the cloze text and optionally extra info
            fields = [cloze_card,""]  # Join extra info with line breaks
            note = genanki.Note(model=model, fields=fields)
            deck.add_note(note)
        except Exception as e:
            logger.error(f"Error in cloze card Anki generation: {e}")
            continue

    apkg_filename = f"./anki_files/{deckName}_{str(current_timestamp)}.apkg"
    if not os.path.exists("anki_files"):
        os.makedirs("anki_files")
    genanki.Package(deck).write_to_file(apkg_filename)

    file_url = None
    with open(apkg_filename, "rb") as f:
        apkg_contents = f.read()
        file_url = upload_flashcard_files(apkg_contents,BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['anki_files_container_name'],user_email,deckName,"anki")
        # file_content_base64 = base64.b64encode(apkg_contents).decode("utf-8")

    os.remove(apkg_filename)
    return file_url

def generate_downloadable_links(deck_name="sample_deck", flash_card_array=[] , deck_id="" , deck_type="anki",user_info={}):
    
    flashcards_pdf_url = None
    if(deck_type=="anki"):
        del_flashcard_files(BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['flashcards_pdf_files_container_name'],user_info['email'],deck_name,"flashcard_pdf")
        flashcards_pdf_url = generate_pdf(flash_card_array,user_info['email'],deck_name)
    elif(deck_type=="mcq"):
        del_flashcard_files(BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['flashcards_pdf_files_container_name'],user_info['email'],deck_name,"flashcard_mcq_pdf")
        flashcards_pdf_url = generate_mcq_pdf(flash_card_array,user_info['email'],deck_name)
    
    text_file_url = None
    try:
        if(deck_type=="anki" or deck_type=="mcq"):
            del_flashcard_files(BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['text_files_container_name'],user_info['email'],deck_name,"text")
            flash_card_text = generate_flash_cards_text(flash_card_array)
            text_file_url = generate_text_file(flash_card_text,user_info['email'],deck_name)
    except Exception as e:
        logger.error("Flash cards text generation error : ",e)
    
    anki_file_url = None
    if deck_type == "cloze":
        del_flashcard_files(BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['anki_files_container_name'],user_info['email'],deck_name,"anki")
        anki_file_url = create_anki_cloze_deck(deck_name, flash_card_array , user_info['email'])
    else:
        del_flashcard_files(BLOB_CONFIG['azure_storage_connectionstring'],BLOB_CONFIG['anki_files_container_name'],user_info['email'],deck_name,"anki")
        anki_file_url = create_anki_deck(deck_name, flash_card_array, user_info['email'])


    db["decks"].update_one(
            {"_id": ObjectId(deck_id)},
            {"$set": {
                    "flashcards": flash_card_array,
                    "flashcards_pdf_url": flashcards_pdf_url,
                    "anki_file_url": anki_file_url,
                    "text_file_url": text_file_url,
                    "total_flash_cards": len(flash_card_array)
                }}
        )

    return {"flashcards_pdf_url": flashcards_pdf_url, "anki_file_url": anki_file_url, "text_file_url": text_file_url, "deck_name": deck_name}


def flash_card_generation_status(deck_id):
    query = {
        '_id': ObjectId(deck_id)
    }
    doc = db["decks"].find_one(query, {'progress': 1})
    return {"progress": doc['progress']}


