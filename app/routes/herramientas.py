from flask import jsonify, request

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Herramienta, Empleado
from app.forms import HerramientaForm

bp = Blueprint('herramientas', __name__)

@bp.route('/')
@login_required
def list_herramientas():
    categoria = request.args.get('categoria', '')
    search = request.args.get('search', '').strip()
    categorias = [
        'Jardinería', 'Limpieza', 'Construcción', 'Electricidad', 'Pintura', 'Herrería', 'Carpintería', 'Otros'
    ]
    query = Herramienta.query
    if categoria and categoria in categorias:
        query = query.filter_by(categoria=categoria)
    if search:
        query = query.filter(
            (Herramienta.nombre.ilike(f"%{search}%")) |
            (Herramienta.codigo.ilike(f"%{search}%"))
        )
    herramientas = query.all()
    total_general = Herramienta.query.count()
    totales_categoria = {cat: Herramienta.query.filter_by(categoria=cat).count() for cat in categorias}
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render_template('herramientas/tabla_herramientas.html', herramientas=herramientas, current_user=current_user)
    return render_template(
        'herramientas/list.html',
        title='Herramientas',
        herramientas=herramientas,
        categorias=categorias,
        categoria_seleccionada=categoria,
        total_general=total_general,
        totales_categoria=totales_categoria,
        search=search
    )
# Endpoint para autocompletar código según categoría
@bp.route('/next_codigo/<categoria>')
@login_required
def next_codigo(categoria):
    prefijos = {
        'Jardinería': 'JAR',
        'Limpieza': 'LIM',
        'Construcción': 'CON',
        'Electricidad': 'ELE',
        'Pintura': 'PIN',
        'Herrería': 'HER',
        'Carpintería': 'CAR',
        'Otros': 'OTR'
    }
    prefijo = prefijos.get(categoria, 'OTR')
    from app.models import Herramienta
    last = Herramienta.query.filter(Herramienta.codigo.like(f"{prefijo}%")).order_by(Herramienta.codigo.desc()).first()
    if last and last.codigo[3:].isdigit():
        num = int(last.codigo[3:]) + 1
    else:
        num = 1
    codigo = f"{prefijo}{num:02d}"
    return jsonify({'codigo': codigo})
@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_herramienta():
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    form = HerramientaForm()
    if form.validate_on_submit():
        # Generar código automático
        categoria = form.categoria.data
        prefijos = {
            'Jardinería': 'JAR',
            'Limpieza': 'LIM',
            'Construcción': 'CON',
            'Electricidad': 'ELE',
            'Pintura': 'PIN',
            'Herrería': 'HER',
            'Carpintería': 'CAR',
            'Otros': 'OTR'
        }
        prefijo = prefijos.get(categoria, 'OTR')
        # Buscar el último código de esa categoría
        from app.models import Herramienta
        last = Herramienta.query.filter(Herramienta.codigo.like(f"{prefijo}%")).order_by(Herramienta.codigo.desc()).first()
        if last and last.codigo[3:].isdigit():
            num = int(last.codigo[3:]) + 1
        else:
            num = 1
        codigo = f"{prefijo}{num:02d}"
        herramienta = Herramienta(
            nombre=form.nombre.data,
            marca=form.marca.data,
            codigo=codigo,
            categoria=form.categoria.data,
            estatus=form.estatus.data,
            responsable_id=form.responsable_id.data if form.responsable_id.data != 0 else None
        )
        db.session.add(herramienta)
        db.session.commit()
        flash('Herramienta creada exitosamente', 'success')
        return redirect(url_for('herramientas.list_herramientas'))
    return render_template('herramientas/create.html', title='Crear Herramienta', form=form)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_herramienta(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    herramienta = Herramienta.query.get_or_404(id)
    form = HerramientaForm(obj=herramienta)
    # Mostrar el código actual en el campo readonly
    form.codigo.data = herramienta.codigo
    if form.validate_on_submit():
        herramienta.nombre = form.nombre.data
        herramienta.marca = form.marca.data
        herramienta.categoria = form.categoria.data
        herramienta.estatus = form.estatus.data
        herramienta.responsable_id = form.responsable_id.data if form.responsable_id.data != 0 else None
        db.session.commit()
        flash('Herramienta actualizada exitosamente', 'success')
        return redirect(url_for('herramientas.list_herramientas'))
    # Establecer valor inicial para el responsable
    if herramienta.responsable_id:
        form.responsable_id.data = herramienta.responsable_id
    else:
        form.responsable_id.data = 0
    return render_template('herramientas/edit.html', title='Editar Herramienta', form=form, herramienta=herramienta)

# Ruta para eliminar herramienta
@bp.route('/delete/<int:id>', methods=['POST', 'GET'])
@login_required
def delete_herramienta(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    herramienta = Herramienta.query.get_or_404(id)
    db.session.delete(herramienta)
    db.session.commit()
    flash('Herramienta eliminada exitosamente', 'success')
    return redirect(url_for('herramientas.list_herramientas'))