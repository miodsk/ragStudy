import datetime
import json
class Colors:
    # 基础颜色
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    # 样式
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'

class Logger:
    @staticmethod
    def _get_time():
        return datetime.datetime.now().strftime("%H:%M:%S")

    @staticmethod
    def _format_msg(message):
        """支持打印字典、列表等对象"""
        if isinstance(message, (dict, list)):
            return json.dumps(message, ensure_ascii=False, indent=2)
        return str(message)

    @classmethod
    def info(cls, message):
        print(f"[{cls._get_time()}] {Colors.BOLD}{Colors.BLUE}[INFO]{Colors.END} {cls._format_msg(message)}")

    @classmethod
    def success(cls, message):
        print(f"[{cls._get_time()}] {Colors.BOLD}{Colors.GREEN}[SUCCESS]{Colors.END} {cls._format_msg(message)}")

    @classmethod
    def warning(cls, message):
        print(f"[{cls._get_time()}] {Colors.BOLD}{Colors.YELLOW}[WARNING]{Colors.END} {cls._format_msg(message)}")

    @classmethod
    def error(cls, message):
        print(f"[{cls._get_time()}] {Colors.BOLD}{Colors.RED}[ERROR]{Colors.END} {cls._format_msg(message)}")

    @classmethod
    def header(cls, message):
        line = "=" * 40
        print(f"\n{Colors.BOLD}{Colors.CYAN}{line}\n{message.center(40)}\n{line}{Colors.END}")

# 为了兼容你习惯的调用方式，可以定义别名
log_info = Logger.info
log_success = Logger.success
log_warning = Logger.warning
log_error = Logger.error
log_header = Logger.header


