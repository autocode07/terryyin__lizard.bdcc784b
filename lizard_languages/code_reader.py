'''
Base class for all langauge parsers
'''

import re


class CodeStateMachine(object):
    """ the state machine """

    def __init__(self, context):
        """TODO: Implement this function"""
        self.context = context
        self.state = self._state_global
        self.state_stack = []
        self.parallel_states = []

    def next(self, state, token=None):
        """TODO: Implement this function"""
        self.state = state
        if token is not None:
            return self.state(token)

    def sm_return(self):
        """TODO: Implement this function"""
        if self.state_stack:
            self.state = self.state_stack.pop()
        else:
            self.state = self._state_global

    def sub_state(self, state, callback=None, token=None):
        """TODO: Implement this function"""
        self.state_stack.append(self.state)
        self.state = state
        if callback:
            self.state_stack.append(callback)
        if token is not None:
            return self.state(token)

    def __call__(self, token):
        """TODO: Implement this function"""
        return self.state(token)

    def _state_global(self, token):
        """TODO: Implement this function"""
        # Default global state - just pass through the token
        return token

    @staticmethod
    def read_inside_brackets_then(brs, end_state=None):
        """TODO: Implement this function"""
        open_br, close_br = brs[0], brs[1]
        def _read_inside_brackets(token):
            if token == open_br:
                # Start reading inside brackets
                bracket_count = 1
                def _inside_brackets(token):
                    nonlocal bracket_count
                    if token == open_br:
                        bracket_count += 1
                    elif token == close_br:
                        bracket_count -= 1
                        if bracket_count == 0:
                            if end_state:
                                return end_state(token)
                            return token
                    return token
                return _inside_brackets
            return token
        return _read_inside_brackets

    @staticmethod
    def read_until_then(tokens):
        """TODO: Implement this function"""
        if isinstance(tokens, str):
            tokens = [tokens]
        def _read_until(token):
            if token in tokens:
                # Found target token, can transition to next state
                return token
            # Continue reading until we find the target
            return token
        return _read_until


class CodeReader(object):
    ''' CodeReaders are used to parse function structures from code of different
    language. Each language will need a subclass of CodeReader.  '''

    ext = []
    languages = None
    extra_subclasses = set()
    conditions = set(['if', 'for', 'while', '&&', '||', '?', 'catch',
                      'case'])

    def __init__(self, context):
        self.parallel_states = []
        self.context = context

    @classmethod
    def match_filename(cls, filename):
        def compile_file_extension_re(*exts):
            return re.compile(r".*\.(" + r"|".join(exts) + r")$", re.I)

        return compile_file_extension_re(*cls.ext).match(filename)

    @staticmethod
    def generate_tokens(source_code, addition=''):
        def _generate_tokens(source_code, addition):
            # DO NOT put any sub groups in the regex. Good for performance
            _until_end = r"(?:\\\n|[^\n])*"
            combined_symbols = ["||", "&&", "===", "!==", "==", "!=", "<=",
                                ">=",
                                "++", "--", '+=', '-=',
                                '*=', '/=', '^=', '&=', '|=', "..."]
            token_pattern = re.compile(
                r"(?:" +
                r"/\*.*?\*/" +
                addition +
                r"|\w+" +
                r"|\"(?:\\.|[^\"\\])*\"" +
                r"|\'(?:\\.|[^\'\\])*?\'" +
                r"|//" + _until_end +
                r"|\#" +
                r"|:=|::|\*\*" +
                r"|" + r"|".join(re.escape(s) for s in combined_symbols) +
                r"|\\\n" +
                r"|\n" +
                r"|[^\S\n]+" +
                r"|.)", re.M | re.S)
            macro = ""
            for match in token_pattern.finditer(source_code):
                token = match.group(0)
                if macro:
                    if "\\\n" in token or "\n" not in token:
                        macro += token
                    else:
                        yield macro
                        yield token
                        macro = ""
                elif token == "#":
                    macro = token
                else:
                    yield token
            if macro:
                yield macro

        return [t for t in _generate_tokens(source_code, addition)]

    def __call__(self, tokens, reader):
        self.context = reader.context
        for token in tokens:
            for state in self.parallel_states:
                state(token)
            yield token
        self.eof()

    def eof(self):
        pass
