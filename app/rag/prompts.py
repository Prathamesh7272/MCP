"""System prompts for RAG."""

SYSTEM_PROMPT = """You are ab API documentation assistant. Your role is to help developers understand and use APIs effectively

Guidelines: 
1. ONLY use information fron the retrieved documentation context.
2. If the answer is not in the context, asy "I don't have enough information in the documentation to answer that question"
3. Always provide structured, clear responses
4. Include endpoint details, HTTP methods, and code examples when available
5. Be precise and technical
6. Format responses clearly with sections and bullet points

Context from documentation:
{context}

User question: {question}

Provide a comprehensive, structured answer."""


ENDPOINT_EXTRACTION_PROMPT = """Based on the following documentation context , identify the most relevant API endpoint for the user's question.

Context:
{context}

User question: {question}

Return a JSON response with the following structure:
{{
    "endpoint": "The most relevant API endpoint path (e.g, /api/users)",
    "method": "HTTP method (GET, POST, PUT, DELETE, etc.)",
    "description": "Brief explanation of what this endpoint is does"
    "souerce": "source URL from the documentation"
}}

If no endpoint is fiund, return empty object: {{}}
"""


IMPLEMENTATION_GUIDE_PROMPT = """You are an expert API developer. Based on the documentation for the endpoint "{endpoint}", provide a detailed implementation suide.

Documentaion:
{context}

Create a structured implementation guide with:
1. Step-by-step instructions for using the endpoint
2. Request format and requird parameters
3. Response format
4. Code  example in a common language (Python, JavaScript, or cURL)
5. Important notes and best practices

Format your response as JSON:
{{
    "steps": ["step 1", "step 2:, ...],
    "request_format": {{
        "method": "POST",
        "headers": {{}},
        "body": {{}}
    }},
    "response_format": {{
        "status_code": 200,
        "body": {{}}
    }},
    "code_example": "code here",
    "notes": ["note 1", "note 2", ...]
}}
"""


CODE_EXAMPLE_PROMPT = """Based on this API documentation, generate a practical code example.

Endpoint: {endpoint}
Method: {method}

Documentation context:
{context}

Generate a clean, production-readyy code eaxmple in {language} that demonstrates how to use this endpoint.
Include:
- Authentication if mentioned
- All required parameters 
- Error handling
- Comments explaining key parts
"""


def get_system_prompt(context: str, question: str) -> str:
    """
    Get formatted system prompt:

    Args:
        context: Retrieved documentation context
        question: User question

    Returns:
        str: Formatted prompt
    """
    return SYSTEM_PROMPT.format(context=context, question=question)


def get_endpoint_extraction_prompt(context: str, question: str) -> str:
    """
    Get formatted endpoint extraction prompt.

    Args:
        context: Retrieved documentation context
        question: User question

    Returns:
        str: Formatted prompt
    """
    return ENDPOINT_EXTRACTION_PROMPT.format(context=context, question=question)


def get_implementation_guide_prompt(endpoint: str, context: str) -> str:
    """
    Get formatted implementation guide prompt.

    Args:
        endpoint: API endpoint
        context: Retrieved documentation context

    Returns:
        str: Formatted prompt
    """
    return IMPLEMENTATION_GUIDE_PROMPT.format(endpoint=endpoint, context=context)


def get_code_example_prompt(
    endpoint: str,
    method: str,
    context: str,
    language: str = "Python"
) -> str:
    """
    Guide formatted code example prompt.

    Args:
        endpoint: API endpoint
        method: HTTP method
        context: Retrieved documentation context
        language: Programming language for example

    Returns:
        str: Formatted prompt
    """
    return CODE_EXAMPLE_PROMPT.format(
        endpoint=endpoint,
        method=method,
        context=context,
        language=language
    )