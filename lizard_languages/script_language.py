'''
Common behaviours of script languages
'''
from .code_reader import CodeReader


class ScriptLanguageMixIn(object):
    # pylint: disable=R0903

    @staticmethod
    def get_comment_from_token(token):
        if token.startswith("#"):
            return token[1:]

    @staticmethod
    def generate_common_tokens(source_code, addition):
        """TODO: Implement this function"""
        import re
    
        if not source_code:
            return addition if addition else []
    
        # Split source code into tokens using regex to handle various delimiters
        # This pattern splits on whitespace and common programming language delimiters
        # while preserving the delimiters as separate tokens
        token_pattern = r'(\s+|[(){}\[\];,.:=+\-*/&|<>!%^~]|\'[^\']*\'|"[^"]*"|\w+)'
        raw_tokens = re.findall(token_pattern, source_code)
    
        # Filter out whitespace tokens and empty strings
        tokens = [token.strip() for token in raw_tokens if token.strip()]
    
        # Add any additional tokens
        if addition:
            if isinstance(addition, list):
                tokens.extend(addition)
            else:
                tokens.append(addition)
    
        return tokens
