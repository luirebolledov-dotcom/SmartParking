class SmartParkingError(Exception): pass
class ErrorValidacion(SmartParkingError): pass
class ErrorStock(SmartParkingError): pass
class ErrorPago(SmartParkingError): pass
class ErrorPersistencia(SmartParkingError): pass
