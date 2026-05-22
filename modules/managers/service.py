from .model import Pagina, Cargo, CargoPagina, Manager
from typing import List, Optional
from datetime import datetime, date
from fastapi import HTTPException, status
from core.security import get_password_hash, verify_password, create_access_token, create_refresh_token

class PaginaService:
    @staticmethod
    async def create_pagina(data: dict) -> Pagina:
        """Cria uma nova página"""
        pagina = Pagina(**data)
        await pagina.save()
        return pagina
    
    @staticmethod
    async def list_paginas() -> List[Pagina]:
        """Lista todas as páginas"""
        return await Pagina.find()
    
    @staticmethod
    async def get_by_id(pagina_id: str) -> Optional[Pagina]:
        """Busca página por ID"""
        return await Pagina.find({"id": pagina_id}).first()
    
    @staticmethod
    async def update_pagina(pagina_id: str, data: dict) -> Optional[Pagina]:
        """Atualiza uma página"""
        pagina = await Pagina.find({"id": pagina_id}).first()
        if not pagina:
            return None
        
        for key, value in data.items():
            if value is not None:
                setattr(pagina, key, value)
        
        await pagina.save()
        return pagina
    
    @staticmethod
    async def delete_pagina(pagina_id: str) -> bool:
        """Deleta uma página"""
        pagina = await Pagina.find({"id": pagina_id}).first()
        if not pagina:
            return False
        await pagina.delete()
        return True


class CargoService:
    @staticmethod
    async def create_cargo(data: dict, pagina_ids: List[str] = []) -> Cargo:
        """
        Cria um novo cargo e associa páginas
        """
        # Cria o cargo
        cargo_data = {k: v for k, v in data.items() if k != 'pagina_ids'}
        cargo = Cargo(**cargo_data)
        await cargo.save()
        
        # Associa as páginas
        if pagina_ids:
            await CargoService.associate_paginas(cargo.id, pagina_ids)
        
        return cargo
    
    @staticmethod
    async def associate_paginas(cargo_id: str, pagina_ids: List[str]):
        """Associa páginas a um cargo (substitui existentes)"""
        # Remove associações antigas
        old_associations = await CargoPagina.find({"cargo_id": cargo_id})
        for assoc in old_associations:
            await assoc.delete()
        
        # Cria novas associações
        for pagina_id in pagina_ids:
            assoc = CargoPagina(cargo_id=cargo_id, pagina_id=pagina_id)
            await assoc.save()
    
    @staticmethod
    async def get_cargo_with_paginas(cargo_id: str) -> Optional[dict]:
        """
        Retorna cargo com páginas populadas
        """
        cargo = await Cargo.find({"id": cargo_id}).first()
        if not cargo:
            return None
        
        # Busca associações
        associations = await CargoPagina.find({"cargo_id": cargo_id})
        
        # Busca páginas
        paginas = []
        for assoc in associations:
            pagina = await Pagina.find({"id": assoc.pagina_id}).first()
            if pagina:
                paginas.append(pagina)
        
        return {
            "id": cargo.id,
            "titulo": cargo.titulo,
            "descricao": cargo.descricao,
            "is_active": cargo.is_active,
            "created_at": cargo.created_at,
            "updated_at": cargo.updated_at,
            "paginas": paginas
        }
    
    @staticmethod
    async def list_cargos() -> List[Cargo]:
        """Lista todos os cargos"""
        return await Cargo.find({"is_active": True})
    
    @staticmethod
    async def get_by_id(cargo_id: str) -> Optional[Cargo]:
        """Busca cargo por ID"""
        return await Cargo.find({"id": cargo_id}).first()
    
    @staticmethod
    async def update_cargo(cargo_id: str, data: dict, pagina_ids: Optional[List[str]] = None) -> Optional[Cargo]:
        """Atualiza um cargo"""
        cargo = await Cargo.find({"id": cargo_id}).first()
        if not cargo:
            return None
        
        for key, value in data.items():
            if value is not None and key != 'pagina_ids':
                setattr(cargo, key, value)
        
        await cargo.save()
        
        # Atualiza páginas se fornecidas
        if pagina_ids is not None:
            await CargoService.associate_paginas(cargo_id, pagina_ids)
        
        return cargo
    
    @staticmethod
    async def delete_cargo(cargo_id: str) -> bool:
        """Desativa um cargo (soft delete)"""
        cargo = await Cargo.find({"id": cargo_id}).first()
        if not cargo:
            return False
        cargo.is_active = False
        await cargo.save()
        return True


class ManagerService:
    @staticmethod
    async def create_manager(data: dict) -> Manager:
        """Cria um novo manager"""
        # Hash da senha
        password = data.pop('password', None)
        if password:
            data['password_hash'] = get_password_hash(password)
        
        # Converte date para datetime para o MongoDB/TabernacleORM
        if 'data_nascimento' in data and isinstance(data['data_nascimento'], date) and not isinstance(data['data_nascimento'], datetime):
            d = data['data_nascimento']
            data['data_nascimento'] = datetime(d.year, d.month, d.day)
        
        manager = Manager(**data)
        await manager.save()
        return manager
    
    @staticmethod
    async def authenticate(identifier: str, password: str, ip_address: Optional[str] = None) -> dict:
        """
        Autentica um manager por email ou telefone
        Retorna dados completos incluindo cargo e páginas
        """
        # Detecta se é email ou telefone
        print(f"[MANAGER AUTH] Tentando autenticar: {identifier}")
        
        if "@" in identifier:
            print(f"[MANAGER AUTH] Identificado como EMAIL")
            manager = await Manager.find({"email": identifier}).first()
        else:
            print(f"[MANAGER AUTH] Identificado como TELEFONE")
            manager = await Manager.find({"telefone": identifier}).first()
        
        if not manager:
            print("[MANAGER AUTH] ❌ Manager não encontrado")
            raise HTTPException(status_code=401, detail="Credenciais inválidas")
        
        if not manager.is_active:
            print("[MANAGER AUTH] ❌ Manager inativo")
            raise HTTPException(status_code=401, detail="Conta inativa")
        
        password_valid = verify_password(password, manager.password_hash)
        print(f"[MANAGER AUTH] Senha válida: {password_valid}")
        
        if not password_valid:
            print("[MANAGER AUTH] ❌ Senha incorreta")
            raise HTTPException(status_code=401, detail="Credenciais inválidas")
        
        # Atualiza último login
        manager.last_login = datetime.utcnow()
        await manager.save()
        
        # Busca cargo com páginas
        cargo_with_paginas = None
        if manager.cargo_id:
            cargo_with_paginas = await CargoService.get_cargo_with_paginas(manager.cargo_id)
        
        print(f"[MANAGER AUTH] ✅ Autenticação bem-sucedida! Manager: {manager.nome}")
        
        return {
            "id": manager.id,
            "nome": manager.nome,
            "sobrenome": manager.sobrenome,
            "email": manager.email,
            "cargo_id": cargo_with_paginas,
            "access_token": create_access_token(manager.id, user_type="manager"),
            "refresh_token": create_refresh_token(manager.id, user_type="manager")
        }
    
    @staticmethod
    async def get_by_id(manager_id: str) -> Optional[Manager]:
        """Busca manager por ID"""
        return await Manager.find({"id": manager_id}).first()
    
    @staticmethod
    async def get_by_email(email: str) -> Optional[Manager]:
        """Busca manager por email"""
        return await Manager.find({"email": email}).first()
    
    @staticmethod
    async def list_managers() -> List[Manager]:
        """Lista todos os managers ativos"""
        return await Manager.find({"is_active": True})
    
    @staticmethod
    async def update_manager(manager_id: str, data: dict) -> Optional[Manager]:
        """Atualiza um manager"""
        manager = await Manager.find({"id": manager_id}).first()
        if not manager:
            return None
        
        # Converte date para datetime para o MongoDB/TabernacleORM
        if 'data_nascimento' in data and isinstance(data['data_nascimento'], date) and not isinstance(data['data_nascimento'], datetime):
            d = data['data_nascimento']
            data['data_nascimento'] = datetime(d.year, d.month, d.day)
            
        for key, value in data.items():
            if value is not None:
                setattr(manager, key, value)
        
        await manager.save()
        return manager
    
    @staticmethod
    async def reset_password(email: str, code: str, new_password: str) -> bool:
        """
        Redefine a senha de um manager com verificação de código.
        """
        from modules.auth.model import VerificationCode
        from datetime import datetime
        
        # Verifica o código
        filters = {"code": code, "email": email, "used": False}
        v_code = await VerificationCode.find(filters).first()
        
        if not v_code:
            raise HTTPException(status_code=400, detail="Código de verificação inválido")
            
        if datetime.utcnow() > v_code.expires_at:
            raise HTTPException(status_code=400, detail="Código de verificação expirado")
            
        manager = await Manager.find({"email": email}).first()
        if not manager:
            raise HTTPException(status_code=404, detail="Manager não encontrado")
        
        # Processo de reset
        manager.password_hash = get_password_hash(new_password)
        await manager.save()
        
        # Invalida o código
        v_code.used = True
        await v_code.save()
        
        return True


# Instâncias dos services
pagina_service = PaginaService()
cargo_service = CargoService()
manager_service = ManagerService()
