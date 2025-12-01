from app import app, db, Product, create_admin

def seed_data():
    with app.app_context():
        db.create_all()
        create_admin()
        
        if Product.query.first():
            print("Products already exist.")
            return

        products = [
            Product(name="Golden IPA", description="Una IPA refrescante con notas cítricas y un amargor equilibrado. Perfecta para días soleados.", price=5.00, category="IPA", image_file="default.jpg"),
            Product(name="Imperial Stout", description="Cerveza oscura, densa y cremosa con sabores a café y chocolate amargo. Ideal para el invierno.", price=7.50, category="Stout", image_file="default.jpg"),
            Product(name="Red Ale", description="Color rojizo intenso con un sabor maltoso y notas de caramelo. Muy fácil de beber.", price=5.50, category="Ale", image_file="default.jpg"),
            Product(name="Honey Lager", description="Suave y ligera con un toque dulce de miel orgánica. Refrescante y única.", price=4.50, category="Lager", image_file="default.jpg"),
            Product(name="Double IPA", description="Para los amantes del lúpulo. Intensa, aromática y con un alto contenido alcohólico.", price=8.00, category="IPA", image_file="default.jpg")
        ]
        
        db.session.add_all(products)
        db.session.commit()
        print("Database seeded with 5 products.")

if __name__ == "__main__":
    seed_data()
