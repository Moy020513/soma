from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager


# Definir el modelo después de importar db
class EmpleadoEstatusPeriodo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(db.Integer, db.ForeignKey('empleado.id'), nullable=False)
    estatus = db.Column(db.String(20), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=True)

    empleado = db.relationship('Empleado', back_populates='estatus_periodos')

    def dias(self):
        if self.fecha_fin:
            return (self.fecha_fin - self.fecha_inicio).days + 1
        else:
            return (date.today() - self.fecha_inicio).days + 1

    def __repr__(self):
        return f'<Periodo {self.estatus} {self.fecha_inicio} - {self.fecha_fin}>'
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager

class Empleado(UserMixin, db.Model):

    def dias_vacaciones_legales(self):
        """
        Calcula los días de vacaciones que le corresponden al empleado según la ley mexicana (2023):
        1er año: 12 días, 2do: 14, 3ro: 16, 4to: 18, 5to: 20, y a partir del 6to aumenta 2 días cada 5 años.
        """
        años = self.antiguedad_anios()
        if años < 1:
            return 0
        if años == 1:
            return 12
        if años == 2:
            return 14
        if años == 3:
            return 16
        if años == 4:
            return 18
        if años == 5:
            return 20
        # A partir del 6to año, aumenta 2 días cada 5 años
        extra = ((años - 6) // 5 + 1) * 2 if años > 5 else 0
        return 20 + extra

    def antiguedad_anios(self):
        """Años completos trabajados desde la fecha de ingreso."""
        hoy = date.today()
        return hoy.year - self.fecha_ingreso.year - ((hoy.month, hoy.day) < (self.fecha_ingreso.month, self.fecha_ingreso.day))

    def dias_vacaciones_tomados(self):
        """Suma los días de todos los periodos de vacaciones con fecha_fin."""
        return sum([
            (p.fecha_fin - p.fecha_inicio).days + 1
            for p in self.estatus_periodos.filter_by(estatus='Vacaciones').all() if p.fecha_fin
        ])

    def dias_vacaciones_disponibles(self):
        """Vacaciones legales menos días ya tomados."""
        return max(self.dias_vacaciones_legales() - self.dias_vacaciones_tomados(), 0)
    def dias_por_estatus(self, estatus):
        """Suma los días de todos los periodos de un estatus dado."""
        return sum([p.dias() for p in self.estatus_periodos.filter_by(estatus=estatus)])

    def periodos_por_estatus(self, estatus):
        """Devuelve la lista de periodos para un estatus dado."""
        return self.estatus_periodos.filter_by(estatus=estatus).all()
    id = db.Column(db.Integer, primary_key=True)
    telefono = db.Column(db.String(10), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    apellido_paterno = db.Column(db.String(100), nullable=False)
    apellido_materno = db.Column(db.String(100))
    nss = db.Column(db.String(20))  # NSS no obligatorio
    curp = db.Column(db.String(18), nullable=False, unique=True)  # CURP obligatorio, 18 caracteres
    fecha_nacimiento = db.Column(db.Date, nullable=False)
    sexo = db.Column(db.String(1), nullable=False)  # 'M' o 'F'
    fecha_ingreso = db.Column(db.Date, nullable=False)
    puesto = db.Column(db.String(100), nullable=False)
    es_supervisor = db.Column(db.Boolean, default=False)
    es_administrador = db.Column(db.Boolean, default=False)
    estatus = db.Column(db.String(20), default='Activo')
    estatus_fecha_inicio = db.Column(db.Date, nullable=True)
    estatus_fecha_fin = db.Column(db.Date, nullable=True)
    username = db.Column(db.String(64), unique=True)
    password_hash = db.Column(db.String(512))
    asignaciones = db.relationship('Asignacion', 
                                  foreign_keys='Asignacion.empleado_id',
                                  backref='empleado_rel', 
                                  lazy='dynamic',
                                  overlaps="asignaciones_empleado,empleado")
    
    # Relaciones
    supervisor_id = db.Column(db.Integer, db.ForeignKey('empleado.id'))
    supervisor = db.relationship('Empleado', remote_side=[id], backref='supervisados')
    
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculo.id'))
    vehiculo = db.relationship('Vehiculo', backref='asignado_a')
    
    # Relaciones sin backref para evitar conflictos
    herramientas = db.relationship('Herramienta', backref='herramienta_responsable', lazy='dynamic')
    ubicaciones = db.relationship('Ubicacion', backref='ubicacion_empleado', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    # Relación con periodos de estatus
    estatus_periodos = db.relationship('EmpleadoEstatusPeriodo', back_populates='empleado', lazy='dynamic', cascade='all, delete-orphan')

    def dias_trabajando(self):
        # Días activos = días desde ingreso menos días en periodos especiales (solo los que tienen fecha_fin)
        dias_totales = (date.today() - self.fecha_ingreso).days + 1
        dias_no_activos = 0
        for estatus in ['Inactivo', 'Vacaciones', 'Incapacidad']:
            dias_no_activos += sum([
                (p.fecha_fin - p.fecha_inicio).days + 1
                for p in self.estatus_periodos.filter_by(estatus=estatus).all() if p.fecha_fin
            ])
        dias_activos = dias_totales - dias_no_activos
        if dias_activos < 0:
            dias_activos = 0
        return dias_activos
    
    def edad(self):
        today = date.today()
        return today.year - self.fecha_nacimiento.year - (
            (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
    
    def __repr__(self):
        return f'<Empleado {self.nombre} {self.apellido_paterno}>'


# Nuevo modelo para contactos de empresa
class EmpresaContacto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20))
    email = db.Column(db.String(120))

    empresa = db.relationship('Empresa', back_populates='contactos')

    def __repr__(self):
        return f'<EmpresaContacto {self.nombre}>'

class Empresa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, unique=True)
    direccion = db.Column(db.Text)
    telefono = db.Column(db.String(20))

    contactos = db.relationship('EmpresaContacto', back_populates='empresa', cascade='all, delete-orphan', lazy='dynamic')

    def __repr__(self):
        return f'<Empresa {self.nombre}>'

class Vehiculo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    marca = db.Column(db.String(50), nullable=False)
    modelo = db.Column(db.String(50), nullable=False)
    año = db.Column(db.Integer, nullable=False)
    placas = db.Column(db.String(10), unique=True, nullable=False)
    kilometraje = db.Column(db.Integer, default=0)
    estatus = db.Column(db.String(20), default='Disponible')
    
    def __repr__(self):
        return f'<Vehiculo {self.marca} {self.modelo} {self.placas}>'

class Herramienta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    marca = db.Column(db.String(100))
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    categoria = db.Column(db.String(50))
    estatus = db.Column(db.String(20), default='Disponible')
    # Relación con el supervisor responsable
    responsable_id = db.Column(db.Integer, db.ForeignKey('empleado.id'))
    responsable = db.relationship('Empleado', backref='herramientas_asignadas', foreign_keys=[responsable_id])
    
    def __repr__(self):
        return f'<Herramienta {self.nombre}>'

class Asignacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    detalles = db.Column(db.Text)
    
    # Relaciones
    empleado_id = db.Column(db.Integer, db.ForeignKey('empleado.id'), nullable=False)
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), nullable=False)
    supervisor_id = db.Column(db.Integer, db.ForeignKey('empleado.id'), nullable=False)
    
    # Definir las relaciones sin backref para evitar conflictos
    empleado = db.relationship('Empleado', foreign_keys=[empleado_id], backref=db.backref('asignaciones_empleado', overlaps="empleado_rel"), overlaps="asignaciones,empleado_rel")
    empresa = db.relationship('Empresa', foreign_keys=[empresa_id], backref='asignaciones_empresa')
    supervisor = db.relationship('Empleado', foreign_keys=[supervisor_id], backref='asignaciones_supervisor')
    
    def __repr__(self):
        return f'<Asignacion {self.id} - {self.fecha}>'

class Ubicacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha_hora = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    latitud = db.Column(db.Float, nullable=False)
    longitud = db.Column(db.Float, nullable=False)
    tipo = db.Column(db.String(10), nullable=False)  # 'entrada' o 'salida'
    
    # Relación con el empleado
    empleado_id = db.Column(db.Integer, db.ForeignKey('empleado.id'), nullable=False)
    
    def __repr__(self):
        return f'<Ubicacion {self.id} - {self.tipo} - {self.fecha_hora}>'

@login_manager.user_loader
def load_user(id):
    return Empleado.query.get(int(id))