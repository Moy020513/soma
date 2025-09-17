from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Empresa
from app.forms import EmpresaForm

bp = Blueprint('empresas', __name__)

def requiere_gerente(func):
    def wrapper(*args, **kwargs):
        if not current_user.es_administrador:
            flash('No tienes permisos para acceder a esta página', 'danger')
            return redirect(url_for('main.index'))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

@bp.route('/')
@login_required
@requiere_gerente
def list_empresas():
    search = request.args.get('search', '').strip()
    query = Empresa.query
    if search:
        query = query.filter(Empresa.nombre.ilike(f"%{search}%"))
    empresas = query.all()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Solo devolver el tbody para el buscador instantáneo
        return render_template('empresas/list.html', empresas=empresas, search=search, ajax_tbody=True)
    return render_template('empresas/list.html', title='Empresas', empresas=empresas, search=search, ajax_tbody=False)

@bp.route('/create', methods=['GET', 'POST'])
@login_required
@requiere_gerente
def create_empresa():
    from app.models import EmpresaContacto
    form = EmpresaForm()
    # Lógica para agregar contacto
    if request.method == 'POST':
        if 'add_contacto' in request.form:
            form.contactos.append_entry()
            return render_template('empresas/create.html', title='Crear Empresa', form=form)
        elif 'remove_contacto' in request.form:
            idx = int(request.form['remove_contacto'])
            if len(form.contactos.entries) > 1:
                form.contactos.entries.pop(idx)
            return render_template('empresas/create.html', title='Crear Empresa', form=form)
    if form.validate_on_submit():
        # Validar que todos los contactos tengan nombre
        error_contacto = False
        for i, subform in enumerate(form.contactos.entries):
            if not subform.form.nombre.data or not subform.form.nombre.data.strip():
                subform.form.nombre.errors.append('El nombre del contacto es obligatorio')
                error_contacto = True
        if error_contacto:
            return render_template('empresas/create.html', title='Crear Empresa', form=form)
        empresa = Empresa(
            nombre=form.nombre.data,
            direccion=form.direccion.data,
            telefono=form.telefono.data
        )
        db.session.add(empresa)
        db.session.flush()  # Para obtener el id antes de commit
        # Guardar contactos
        for subform in form.contactos.entries:
            contacto = EmpresaContacto(
                empresa_id=empresa.id,
                nombre=subform.form.nombre.data,
                telefono=subform.form.telefono.data,
                email=subform.form.email.data
            )
            db.session.add(contacto)
        db.session.commit()
        flash('Empresa creada exitosamente', 'success')
        return redirect(url_for('empresas.list_empresas'))
    return render_template('empresas/create.html', title='Crear Empresa', form=form)


@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@requiere_gerente
def edit_empresa(id):
    from app.models import EmpresaContacto
    empresa = Empresa.query.get_or_404(id)
    # Prepopulate contactos
    if request.method == 'GET':
        form = EmpresaForm(obj=empresa)
        contactos = empresa.contactos.all()
        while len(form.contactos) < len(contactos):
            form.contactos.append_entry()
        for i, contacto in enumerate(contactos):
            form.contactos[i].nombre.data = contacto.nombre
            form.contactos[i].telefono.data = contacto.telefono
            form.contactos[i].email.data = contacto.email
    else:
        form = EmpresaForm()
        # Lógica para agregar contacto
        if 'add_contacto' in request.form:
            form.contactos.append_entry()
            return render_template('empresas/edit.html', title='Editar Empresa', form=form, empresa=empresa)
        elif 'remove_contacto' in request.form:
            idx = int(request.form['remove_contacto'])
            if len(form.contactos.entries) > 1:
                form.contactos.entries.pop(idx)
            return render_template('empresas/edit.html', title='Editar Empresa', form=form, empresa=empresa)
    if form.validate_on_submit():
        # Validar que todos los contactos tengan nombre
        error_contacto = False
        for i, subform in enumerate(form.contactos.entries):
            if not subform.form.nombre.data or not subform.form.nombre.data.strip():
                subform.form.nombre.errors.append('El nombre del contacto es obligatorio')
                error_contacto = True
        if error_contacto:
            return render_template('empresas/edit.html', title='Editar Empresa', form=form, empresa=empresa)
        empresa.nombre = form.nombre.data
        empresa.direccion = form.direccion.data
        empresa.telefono = form.telefono.data
        EmpresaContacto.query.filter_by(empresa_id=empresa.id).delete()
        for subform in form.contactos.entries:
            contacto = EmpresaContacto(
                empresa_id=empresa.id,
                nombre=subform.form.nombre.data,
                telefono=subform.form.telefono.data,
                email=subform.form.email.data
            )
            db.session.add(contacto)
        db.session.commit()
        flash('Empresa actualizada exitosamente', 'success')
        return redirect(url_for('empresas.list_empresas'))
    return render_template('empresas/edit.html', title='Editar Empresa', form=form, empresa=empresa)


@bp.route('/delete/<int:id>')
@login_required
@requiere_gerente
def delete_empresa(id):
    empresa = Empresa.query.get_or_404(id)
    
    # Primero eliminar todas las asignaciones relacionadas
    from app.models import Asignacion
    asignaciones = Asignacion.query.filter_by(empresa_id=id).all()
    
    for asignacion in asignaciones:
        db.session.delete(asignacion)
    
    # Ahora eliminar la empresa
    db.session.delete(empresa)
    db.session.commit()
    
    flash('Empresa y sus asignaciones eliminadas exitosamente', 'success')
    return redirect(url_for('empresas.list_empresas'))