import json

with open('openapi.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

def get_type(prop):
    if 'enum' in prop:
        return ' | '.join(f"'{x}'" for x in prop['enum'])
        
    t = prop.get('type', 'any')
    if t in ['integer', 'number']: return 'number'
    if t == 'string': return 'string'
    if t == 'boolean': return 'boolean'
    if t == 'array': return get_type(prop.get('items', {})) + '[]'
    if '$ref' in prop: return prop['$ref'].split('/')[-1]
    if 'anyOf' in prop:
        types = []
        for x in prop['anyOf']:
            if '$ref' in x: types.append(x['$ref'].split('/')[-1])
            elif x.get('type') == 'null': types.append('null')
            elif 'enum' in x: types.append(' | '.join(f"'{e}'" for e in x['enum']))
            else: types.append(get_type(x))
        return ' | '.join(types)
    if t == 'object': return 'Record<string, any>'
    return 'any'

output = ['# API Contracts (TypeScript Interfaces)', '', 'Tài liệu này cung cấp toàn bộ các Type/Interface được sinh tự động từ Backend, khớp 100% với code hiện tại.', '', '```typescript']
schemas = data.get('components', {}).get('schemas', {})

for name, schema in schemas.items():
    if 'enum' in schema:
        opts = ' | '.join(f"'{x}'" for x in schema['enum'])
        output.append(f'export type {name} = {opts};\n')
        continue
    
    output.append(f'export interface {name} {{')
    required = set(schema.get('required', []))
    props = schema.get('properties', {})
    for p_name, p_schema in props.items():
        req = '' if p_name in required else '?'
        p_type = get_type(p_schema)
        
        # CUSTOM ENUM OVERRIDES (STRICT TYPING WITHOUT (string & {}))
        if p_name == 'role_code':
            p_type = p_type.replace('string', "'SUPER_ADMIN' | 'TENANT_ADMIN' | 'BROKER'")
        elif name == 'PermissionOut' and p_name == 'code':
            p_type = p_type.replace('string', "'tenant.read' | 'tenant.update' | 'user.manage' | 'role.manage' | 'listing.create' | 'listing.read' | 'listing.update' | 'listing.delete' | 'client.create' | 'client.read' | 'client.update' | 'client.delete' | 'search.read' | 'search.create' | 'chat.read' | 'chat.create'")
        elif p_name == 'listing_type':
            p_type = p_type.replace('string', "'sale' | 'rent'")
        elif p_name == 'property_type':
            p_type = p_type.replace('string', "'apartment' | 'house' | 'villa' | 'land'")
        elif p_name == 'sender_type':
            p_type = p_type.replace('string', "'user' | 'ai' | 'system'")
        elif p_name == 'message_type':
            p_type = p_type.replace('string', "'text' | 'image' | 'tool_call' | 'system'")
        elif p_name == 'status' and name == 'ListingUpdate':
            p_type = p_type.replace('string', "'active' | 'draft' | 'inactive'")

        output.append(f'  {p_name}{req}: {p_type};')
    output.append('}\n')

output.append('```')

with open('docs/fe_api_contracts.md', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print('Done')
