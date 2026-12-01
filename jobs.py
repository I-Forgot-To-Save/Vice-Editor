"""Background operations. Workers never touch Qt widgets."""
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

class Worker(QObject):
    result=pyqtSignal(object)
    failed=pyqtSignal(str)
    finished=pyqtSignal()
    def __init__(self, operation):
        super().__init__();self.operation=operation
    @pyqtSlot()
    def run(self):
        try:self.result.emit(self.operation())
        except Exception as exc:self.failed.emit(str(exc))
        finally:self.finished.emit()
