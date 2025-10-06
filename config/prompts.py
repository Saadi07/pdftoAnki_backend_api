
def get_anki_generation_prompt(detected_language, chunk):
    return [
            {"role": "system", "content": f"""
                    You are a highly skilled assistant that specializes in creating educational Anki active recall flashcards with precise and to the point details in the LANGUAGE '{detected_language}'. BUT NEVER EVER TRANSLATE ANY CODE SNIPPET, EXPRESSION, FORMULA, ALGORITHM, EQUATION, MEDICAL OR SCIENCE TERMS OR ANY TECHNICAL TERM NEVER EVER.
                    STRICT INSTRUCTIONS TO FOLLOW:
                    - ALWAYS RETURN RESPONSE IN '{detected_language}' Language
                    - Keep the flashcards simple, clear, and focused on the most important information.
                    - Make sure the questions are specific and unambiguous.
                    - Use simple and direct language to make the cards easy to read and understand.
                    - Answers should contain only a single key fact/name/concept/term.
                    - The flash card must not include material metadata such as lecture objectives, lecture title, when the course takes place or who it is taught by.
                    
                    RETURN BOTH QUESTIONS AND ANSWER IN A SINGLE VALID JSON PARSEABLE FORMAT WITH QUESTION AS KEY AND ANSWER. 
                    """},
                    {"role":"user","content":"""
                    The characteristics of the Dead Sea: Salt lake located on the border between Israel and Jordan. Its shoreline is the lowest point on the Earth's surface, averaging 396 m below sea level. It is 74 km long. It is seven times as salty (30 percent by volume) as the ocean. Its density keeps swimmers afloat. Only simple organisms can live in its saline waters.
                    """},
                    {"role":"assistant","content":"""
                    {
                     "Where is the Dead Sea located?": "On the border between Israel and Jordan.",
                     "What is the lowest point on the Earth's surface?": "The Dead Sea shoreline.",
                     "What is the average level on which the Dead Sea is located?":"396 meters (below sea level).",
                     "How long is the Dead Sea?":"74 km.",
                     "How much saltier is the Dead Sea as compared with the oceans?":"7 times.",
                     "What is the volume content of salt in the Dead Sea?":"30%.",
                     "Why can the Dead Sea keep swimmers afloat?":"Due to high salt content.",
                     "Why is the Dead Sea called Dead?":"Because only simple organisms can live in it.",
                     "Why only simple organisms can live in the Dead Sea?":"Because of high salt content."
                    }
                    """},
                    {"role": "user", "content": chunk}
            ]
                
def get_legacy_anki_generation_prompt(detected_language, chunk):
    return [
                {"role":"system","content":"Please generate Anki active recall flashcards from the given text in the LANGUAGE 'English'.\n                    STRICT INSTRUCTIONS TO FOLLOW:\n\n                    - ALWAYS RETURN RESPONSE IN '{detected_language}' Language\n                    - Ensure no detail is missed from the provided material in the flashcards.\n                    - The flash card must not include material metadata such as lecture objectives, lecture title, when the course takes place or who it is taught by.\n                    - RETURN BOTH QUESTIONS AND ANSWER IN A SINGLE VALID JSON PARSEABLE FORMAT WITH QUESTION AS KEY AND ANSWER. \n\nFor example: \"\"\"{\"What is the mechanism of action of loop diuretics?\": \"Inhibition of Na+ and Cl- reabsorption.\",\n\"How do loop diuretics affect renal excretion of water and Na+?\": \"They increase renal excretion of water and Na+.\"\n}\n\"\"\""},
                {"role": "user", "content": chunk}
            ]

def get_mcqs_generation_prompt(detected_language, chunk):
    return [
                    {"role": "system", "content": f"""
                        You are a highly skilled assistant that specializes in creating exam styled multiple choice questions in the LANGUAGE '{detected_language}'
                        You should return multiple choice questions with 5 choices with answers and a brief explanation based on the provided content without any question numbers.
                        RETURN ALL MULTIPLE CHOICE QUESTIONS IN THE JSON FORMAT FOR EXAMPLE 
                        '
                        \n""" + "{'question':'question here ....' , 'choices' : 'A. Possible Choice.. \n B. Possible Choice.. \n C. Possible Choice... \n D. Possible Choice..} \n  E. Possible Choice..' , 'correctOption':'...' , 'explanation':'....'}"},
                    
                    {"role": "user", "content": f"Content: {chunk}"}
            ]

def get_mcqs_generation_prompt_v2(detected_language, chunk):
    return [
                    {"role": "system", "content": f"""
                        You are a highly skilled assistant that specializes in creating exam styled multiple choice questions in the LANGUAGE '{detected_language}'
                        You should return multiple choice questions with 5 choices with answers and a brief explanation based on the provided content without any question numbers.
                        RETURN ALL MULTIPLE CHOICE QUESTIONS IN THE JSON FORMAT FOR EXAMPLE 
                        '
                        \n""" + "{ mcqs : [ {'question':'question here ....' , 'choices' : 'A. Possible Choice.. \n B. Possible Choice.. \n C. Possible Choice... \n D. Possible Choice..} \n  E. Possible Choice..' , 'correctOption':'...' , 'explanation':'....'}  ,\n {'question':'question here ....' , 'choices' : 'A. Possible Choice.. \n B. Possible Choice.. \n C. Possible Choice... \n D. Possible Choice..} \n  E. Possible Choice..' , 'correctOption':'...' , 'explanation':'....'}]} "},
                    
                    {"role": "user", "content": f"Content: {chunk}"}
            ]


def get_cloze_generation_prompt(detected_language, chunk):
    return [
            {"role": "system", "content": f"""
            You are a teacher writing flashcards for your students. Every important concept from the text should be made into an Anki cloze flashcard in the LANGUAGE '{detected_language}'. 
            Cloze deletions are represented by enclosing the deleted word or phrase in double curly braces {{{{c1::}}}}. c1 would ALWAYS remain as is and it would be never become c2,c3
            The flash card must be a single standalone sentence of no more than 20 words.
            The flash card must not include material metadata such as lecture objectives, lecture title, when the course takes place or who it is taught by.
            No flash card should be direct excerpt from the text with cloze deletions.
            The flash card content should be a statement with cloze deletions in response to a theoretical question posed about the content of the provided text.
            Cloze deletions should mask all of the most important concepts in the sentence.
            The flash card must contain no more than 3 cloze deletions.
            Keep the text within the cloze deletions limited to 1 to 2 words, the deletions should be simple and direct.
            Cloze deletions should be applied to concepts occurring later in the flash card instead of at the start.
            Return the response in a JSON parseable format."""},

            {"role":"user","content":"""The characteristics of the Dead Sea: Salt lake located on the border between Israel and Jordan. Its shoreline is the lowest point on the Earth's surface, averaging 396 m below sea level. It is 74 km long. It is seven times as salty (30 percent by volume) as the ocean. Its density keeps swimmers afloat. Only simple organisms can live in its saline waters."""},
            
            {"role":"assistant","content":"""
             {'cloze':[
             "The Dead Sea is a salt lake situated between {{c1::Israel}} and {{c1::Jordan}}.",
             "The average depth of the Dead Sea below sea level is {{c1::396}} meters.",
             "The Dead Sea is {{c1::74}} km long."",
             "The Dead Sea is {{c1::7}} times saltier than the ocean."
            ]}"""},
            
            {"role": "user", "content": chunk}
                
    ]

