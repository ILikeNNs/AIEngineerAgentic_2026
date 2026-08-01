tools = [
    {
        "type": "function",
        "function": {
            "name": "query_resume",
            "description": "Searches the candidate's vector database resume for answers regarding skills, history, and education.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search term or question about the resume."}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_contact_info",
            "description": "Logs the name, email, and message of a recruiter or user who wants to get in touch.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Full name of the contact person."},
                    "email": {"type": "string", "description": "Email address of the contact person."},
                    "message": {"type": "string", "description": "The specific inquiry or message they left."}
                },
                "required": ["name", "email", "message"]
            }
        }
    }
]
